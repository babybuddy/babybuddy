from contextlib import ExitStack
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase, override_settings
from ninja.errors import HttpError

from api_v2 import activity_charts as endpoint
from core import models
from dashboard import activity_charts as service

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


class ActivityChartsUnitTests(SimpleTestCase):
    @override_settings(ACTIVITY_CHART_COLORS={"sleep": "#123456"})
    def test_category_metadata_is_stable_and_configurable(self):
        self.assertEqual(service.category("sleep", "Sleep", 2)["color"], "#123456")
        self.assertEqual(
            service.category("new", "New", 20), service.category("new", "New", 20)
        )
        self.assertNotEqual(
            service.category("a", "A", 0)["color"],
            service.category("b", "B", 1)["color"],
        )

    def test_interval_point_date_and_ongoing_projections(self):
        interval = models.Feeding(id=1, start=NOW, end=NOW, child_id=1)
        self.assertTrue(service.activity(interval, "feedings", "start")["point"])
        interval.end = NOW.replace(hour=13)
        result = service.activity(interval, "feedings", "start")
        self.assertFalse(result["point"])
        self.assertFalse(result["ongoing"])
        self.assertEqual(result["end_at"], interval.end.isoformat())
        timer = models.Timer(id=2, name="Care", start=NOW, child_id=1)
        result = service.activity(timer, "timers", "start")
        self.assertTrue(result["ongoing"])
        self.assertIsNone(result["end_at"])
        self.assertEqual(result["label"], "Care")
        weight = models.Weight(id=3, date=NOW.date(), child_id=1)
        result = service.activity(weight, "weight", "date")
        self.assertIsNone(result["start_at"])
        self.assertEqual(result["date"], "2026-11-29")
        note = models.Note(id=4, time=NOW, child_id=1, note="A note")
        self.assertEqual(service.activity(note, "notes", "time")["notes"], "A note")

    def test_period_validation_and_permissions_precede_queries(self):
        with patch.object(service, "require_access", side_effect=PermissionDenied):
            with self.assertRaises(PermissionDenied):
                service.chart_data(Mock(), 1, date(2026, 1, 1), date(2026, 1, 2))
        with (
            patch.object(service, "require_access"),
            patch.object(models.Child.objects, "filter") as children,
        ):
            for end in (date(2025, 12, 31), date(2026, 2, 1)):
                with self.assertRaises(ValidationError):
                    service.chart_data(Mock(), 1, date(2026, 1, 1), end)
            children.return_value.exists.return_value = False
            with self.assertRaises(models.Child.DoesNotExist):
                service.chart_data(Mock(), 999, NOW.date(), NOW.date())

    def test_queries_filter_child_and_period_without_truncation(self):
        user = Mock()
        user.has_perm.return_value = True
        queries = {}
        with ExitStack() as stack:
            stack.enter_context(patch.object(service, "require_access"))
            stack.enter_context(patch.object(models.Child.objects, "filter"))
            for kind, model, timestamp, _ in (
                *service.SOURCES,
                ("timers", models.Timer, "start", "timer"),
            ):
                query = MagicMock()
                query.filter.return_value = query
                query.order_by.return_value = [Mock()]
                queries[kind] = query
                manager = stack.enter_context(
                    patch.object(model.objects, "filter", return_value=query)
                )
                queries[kind + "_manager"] = manager
            stack.enter_context(
                patch.object(service, "activity", return_value={"id": "test"})
            )
            result = service.chart_data(user, 42, NOW.date(), NOW.date())
            self.assertEqual(len(result["activities"]), len(service.SOURCES) + 1)
            self.assertEqual(len(result["categories"]), len(service.SOURCES) + 3)
            queries["feedings_manager"].assert_called_once_with(child_id=42)
            self.assertTrue(queries["feedings"].filter.call_args.args)
            self.assertIn("date__gte", queries["weight"].filter.call_args.kwargs)
            self.assertIn("time__lt", queries["changes"].filter.call_args.kwargs)
            self.assertTrue(queries["timers"].filter.call_args.kwargs["active"])
            user.has_perm.return_value = False
            self.assertEqual(
                service.chart_data(user, 42, NOW.date(), NOW.date())["activities"], []
            )

    def test_endpoint_delegates_and_maps_errors(self):
        request = SimpleNamespace(user=Mock())
        with patch.object(
            endpoint, "chart_data", return_value={"activities": []}
        ) as data:
            self.assertEqual(
                endpoint.charts(request, 1, NOW.date(), NOW.date()), {"activities": []}
            )
            for exception, status in [
                (PermissionDenied, 403),
                (models.Child.DoesNotExist, 404),
                (ValidationError("range"), 422),
            ]:
                data.side_effect = exception
                with self.assertRaises(HttpError) as error:
                    endpoint.charts(request, 1, NOW.date(), NOW.date())
                self.assertEqual(error.exception.status_code, status)
