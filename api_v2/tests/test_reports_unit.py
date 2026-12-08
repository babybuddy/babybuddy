"""Report authorization, ORM boundaries and endpoint error contracts."""

from datetime import date, datetime, timezone as dt_timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch
from django.core.exceptions import PermissionDenied
from django.test import SimpleTestCase
from django.utils import timezone
from ninja.errors import HttpError
import plotly.graph_objects as go
from api_v2 import reports as endpoint
from core import models
from reports import services
from reports.catalog import REPORTS


class ReportUnitTests(SimpleTestCase):
    def setUp(self):
        self.user = Mock(is_active=True)
        self.user.has_perms.return_value = True
        self.user.has_perm.return_value = True
        self.expired = patch.object(services, "access_expired", return_value=False)
        self.expired.start()
        self.addCleanup(self.expired.stop)

    def test_catalog_lists_all_reports_and_filters_permissions(self):
        self.assertEqual(len(services.report_catalog(self.user)), 25)
        self.user.has_perms.side_effect = (
            lambda permissions: permissions[-1] == "core.view_weight"
        )
        self.assertEqual(
            [item["id"] for item in services.report_catalog(self.user)],
            ["weight"],
        )
        for active, view, expired in [
            (False, True, False),
            (True, False, False),
            (True, True, True),
        ]:
            self.user.is_active = active
            self.user.has_perm.return_value = view
            with (
                patch.object(services, "access_expired", return_value=expired),
                self.assertRaises(PermissionDenied),
            ):
                services.report_catalog(self.user)

    def test_permission_check_precedes_child_lookup(self):
        self.user.has_perms.return_value = False
        with (
            patch.object(models.Child.objects, "get") as lookup,
            self.assertRaises(PermissionDenied),
        ):
            services.report_data(self.user, 1, "weight")
        lookup.assert_not_called()
        with self.assertRaises(KeyError):
            services.report_data(self.user, 1, "unknown")

    def test_all_reports_query_complete_child_records_and_use_correct_calculation(self):
        child = SimpleNamespace(birth_date=date(2026, 1, 1), due_date=date(2026, 2, 1))
        for key, definition in REPORTS.items():
            if definition.model in (
                "MilestoneAchievement",
                "Incident",
                "ActivityEntry",
                "Weight",
                "Height",
                "HeadCircumference",
                "BMI",
                "Temperature",
                "Medication",
            ) or key in (
                "feeding-foods",
                "feeding-amounts",
                "pumping-duration",
                "feeding-intervals",
                "diaper-lifetimes",
                "feeding-pattern",
                "sleep-pattern",
            ):
                continue
            with self.subTest(report=key):
                query = MagicMock()
                query.count.return_value = 4
                query.filter.return_value = query
                query.order_by.return_value = query
                figure = go.Figure(
                    go.Scatter(
                        x=[datetime(2026, 1, 1, 12, tzinfo=dt_timezone.utc)], y=[2]
                    )
                )
                with (
                    patch.object(models.Child.objects, "get", return_value=child),
                    patch.object(
                        getattr(models, definition.model).objects,
                        "filter",
                        return_value=query,
                    ) as manager,
                    patch.object(
                        services.graphs, definition.graph, return_value=figure
                    ) as graph,
                    patch.object(
                        models.WeightPercentile.objects, "filter", return_value=[]
                    ),
                    patch.object(
                        models.HeightPercentile.objects, "filter", return_value=[]
                    ),
                    timezone.override("America/Sao_Paulo"),
                ):
                    result = services.report_data(self.user, 17, key)
                manager.assert_called_once_with(child=child)
                self.assertEqual(graph.call_args.kwargs, {"as_figure": True})
                self.assertEqual(result["data"][0]["x"], ["2026-01-01T09:00:00"])
                self.assertEqual(result["data"][0]["y"], [2])
                self.assertNotIn("template", result["layout"])
                if definition.model in ("Height", "Weight"):
                    self.assertEqual(
                        graph.call_args.args[1:], ([], child.birth_date, child.due_date)
                    )
                if key == "diaper-amounts":
                    query.filter.assert_called_once_with(amount__gt=0)
                if key in ("sleep-pattern", "sleep-totals", "feeding-pattern"):
                    query.order_by.assert_called_once_with("start")

    def test_empty_reports_and_generator_empty_result(self):
        with (
            patch.object(models.Child.objects, "get"),
            patch.object(models.DiaperChange.objects, "filter") as manager,
            patch.object(
                services.graphs, "diaperchange_intervals", return_value=(None, None)
            ),
        ):
            manager.return_value.count.return_value = 0
            self.assertEqual(
                services.report_data(self.user, 1, "diaper-intervals"),
                {"data": [], "layout": {}},
            )
            manager.return_value.count.return_value = 2
            self.assertEqual(
                services.report_data(self.user, 1, "diaper-intervals"),
                {"data": [], "layout": {}},
            )

    def test_endpoint_success_and_errors(self):
        request = Mock(user=self.user)
        with patch.object(endpoint, "report_catalog", return_value=[]) as catalog:
            self.assertEqual(endpoint.catalog(request), [])
            catalog.assert_called_once_with(self.user)
        with patch.object(
            endpoint, "report_data", return_value={"data": [], "layout": {}}
        ) as detail:
            self.assertEqual(endpoint.detail(request, "weight", 1)["data"], [])
            detail.assert_called_once_with(self.user, 1, "weight", "auto", "type")
        for exception, status in [
            (PermissionDenied, 403),
            (KeyError, 404),
            (models.Child.DoesNotExist, 404),
        ]:
            with (
                patch.object(endpoint, "report_data", side_effect=exception),
                self.assertRaises(HttpError) as caught,
            ):
                endpoint.detail(request, "weight", 1)
            self.assertEqual(caught.exception.status_code, status)
        with (
            patch.object(endpoint, "report_catalog", side_effect=PermissionDenied),
            self.assertRaises(HttpError) as caught,
        ):
            endpoint.catalog(request)
        self.assertEqual(caught.exception.status_code, 403)
