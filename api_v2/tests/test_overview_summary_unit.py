"""Unit coverage for overview summaries, with ORM and authorization isolated."""

from datetime import date, datetime, timezone as utc
from types import SimpleNamespace
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo
from django.core.exceptions import PermissionDenied
from django.test import SimpleTestCase
from django.utils import timezone, translation
from ninja.testing import TestClient
from dashboard import activity_summary as service
from api_v2 import activity_summary as api
from dashboard.workspace.i18n import messages


class OverviewSummaryTests(SimpleTestCase):
    def setUp(self):
        self.user = Mock(is_active=True)
        self.user.has_perm.return_value = True
        self.day = date(2026, 11, 30)
        self.expiry = patch.object(service, "access_expired", return_value=False)
        self.expiry.start()
        self.addCleanup(self.expiry.stop)

    def test_permission_checks_precede_reads(self):
        for active, expired, permission in [
            (False, False, True),
            (True, True, True),
            (True, False, False),
        ]:
            self.user.is_active = active
            self.user.has_perm.return_value = permission
            with (
                patch.object(service, "access_expired", return_value=expired),
                patch.object(service.Child.objects, "get") as lookup,
                self.assertRaises(PermissionDenied),
            ):
                service.activity_summary(self.user, self.day, 1)
            lookup.assert_not_called()

    def test_denied_resources_are_absent_and_all_children_need_no_lookup(self):
        self.user.has_perm.side_effect = lambda name: name == "core.view_child"
        with (
            patch.object(service.Incident.objects, "filter") as incidents,
            patch.object(service.ActivityEntry.objects, "filter") as activities,
            patch.object(service.Child.objects, "get") as children,
        ):
            self.assertEqual(
                service.activity_summary(self.user, self.day),
                {"incidents": None, "activities": None},
            )
        incidents.assert_not_called()
        activities.assert_not_called()
        children.assert_not_called()

    def test_daily_counts_latest_and_overlapping_completed_duration(self):
        lower = datetime(2026, 11, 30, tzinfo=utc.utc)
        upper = datetime(2026, 12, 1, tzinfo=utc.utc)
        incidents = Mock()
        incidents.count.return_value = 2
        incidents.select_related.return_value.order_by.return_value.first.return_value = SimpleNamespace(
            time=lower, situation="Reflux"
        )
        activities = Mock()
        completed = Mock()
        activities.filter.side_effect = lambda **kw: (
            completed
            if kw.get("ended_at__isnull") is False
            else SimpleNamespace(count=lambda: 3)
        )
        completed.filter.return_value.count.return_value = 4
        completed.filter.return_value.values_list.return_value = [(lower, upper)]
        child = object()
        with (
            timezone.override("UTC"),
            patch.object(service.Child.objects, "get", return_value=child),
            patch.object(
                service.Incident.objects, "filter", return_value=incidents
            ) as iq,
            patch.object(
                service.ActivityEntry.objects, "filter", return_value=activities
            ) as aq,
        ):
            result = service.activity_summary(self.user, self.day, 1)
        iq.assert_called_once_with(child=child, time__gte=lower, time__lt=upper)
        aq.assert_called_once_with(child=child)
        self.assertEqual(
            result["incidents"],
            {"count": 2, "latest_at": lower.isoformat(), "latest_name": "Reflux"},
        )
        self.assertEqual(
            result["activities"],
            {"completed": 4, "running": 3, "duration_seconds": 86400},
        )
        incidents.select_related.return_value.order_by.return_value.first.return_value = (
            None
        )
        self.user.has_perm.side_effect = (
            lambda name: name != "custom_activities.view_activityentry"
        )
        with patch.object(service.Incident.objects, "filter", return_value=incidents):
            result = service.activity_summary(self.user, self.day)
        self.assertIsNone(result["incidents"]["latest_at"])
        self.assertEqual(result["incidents"]["latest_name"], "")

    def test_overlap_clips_and_handles_repeated_hour(self):
        zone = ZoneInfo("America/New_York")
        start = datetime(2026, 11, 1, 1, 45, tzinfo=zone, fold=0)
        end = datetime(2026, 11, 1, 1, 15, tzinfo=zone, fold=1)
        lower = datetime(2026, 11, 1, tzinfo=zone)
        upper = datetime(2026, 11, 2, tzinfo=zone)
        self.assertEqual(service.overlap_seconds(start, end, lower, upper), 1800)
        self.assertEqual(service.overlap_seconds(lower, upper, start, end), 1800)
        self.assertEqual(service.overlap_seconds(lower, lower, start, end), 0)

    def test_typed_endpoint_errors_validation_and_translations(self):
        client = TestClient(api.router)
        with patch.object(
            api,
            "activity_summary",
            return_value={"incidents": None, "activities": None},
        ) as call:
            response = client.get(
                "/overview/activity-summary/?day=2026-11-30&child_id=1", user=self.user
            )
            self.assertEqual(response.status_code, 200)
            call.assert_called_once_with(self.user, self.day, 1)
            self.assertEqual(
                client.get("/overview/activity-summary/?day=invalid").status_code, 422
            )
            self.assertEqual(
                client.get("/overview/activity-summary/?day=9999-12-31").status_code,
                422,
            )
        for error, status in [
            (PermissionDenied(), 403),
            (service.Child.DoesNotExist(), 404),
        ]:
            with patch.object(api, "activity_summary", side_effect=error):
                self.assertEqual(
                    client.get(
                        "/overview/activity-summary/?day=2026-11-30"
                    ).status_code,
                    status,
                )
        with translation.override("pt-br"):
            self.assertEqual(messages()["Collapse"], "Recolher")
            self.assertEqual(messages()["Currently in progress"], "Em andamento agora")
