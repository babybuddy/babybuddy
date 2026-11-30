"""Daily reporting rules and authorized query boundaries without a database."""

from datetime import datetime, timezone as dt_timezone
from types import SimpleNamespace as Row
from unittest.mock import Mock, patch
from django.core.exceptions import PermissionDenied
from django.test import SimpleTestCase
from django.utils import timezone, translation
from reports import activity_events as events, services
from reports.catalog import REPORTS


def stamp(value):
    return datetime.fromisoformat(value).replace(tzinfo=dt_timezone.utc)


def entry(start, end, name="Ball", category="Movement"):
    return Row(
        started_at=stamp(start),
        ended_at=stamp(end) if end else None,
        revision=Row(definition_id=1, name=name, category_name=category),
    )


class ActivityReportTests(SimpleTestCase):
    def test_incidents_group_by_identity_and_local_date(self):
        with timezone.override("America/Sao_Paulo"):
            result = events.incidents(
                [
                    Row(
                        situation_id=1,
                        situation="Reflux",
                        time=stamp("2026-01-02T01:00:00"),
                    ),
                    Row(
                        situation_id=1,
                        situation="Reflux",
                        time=stamp("2026-01-02T02:00:00"),
                    ),
                    Row(
                        situation_id=2,
                        situation="Fever",
                        time=stamp("2026-01-02T12:00:00"),
                    ),
                ]
            )
        self.assertEqual(result["data"][0]["x"], ["2026-01-01", "2026-01-02"])
        self.assertEqual(result["data"][0]["y"], [2, 0])
        self.assertEqual(result["data"][1]["y"], [0, 1])
        self.assertEqual(events.incidents([])["data"], [])

    def test_completed_counts_preserve_revision_and_ignore_open_entries(self):
        with timezone.override("UTC"):
            result = events.custom_activities(
                [
                    entry("2026-01-01T23:30:00", "2026-01-02T00:30:00"),
                    entry("2026-01-01T12:00:00", "2026-01-01T12:00:00"),
                    entry("2026-01-02T12:00:00", None),
                    entry("2026-01-02T12:00:00", "2026-01-02T13:00:00", name="Renamed"),
                ]
            )
        self.assertEqual(result["data"][0]["y"], [2, 0])
        self.assertEqual(result["data"][0]["name"], "Ball · Movement")
        self.assertEqual(result["data"][1]["name"], "Renamed · Movement")

    def test_duration_splits_at_midnight_and_keeps_zero(self):
        with timezone.override("UTC"):
            result = events.custom_activities(
                [
                    entry("2026-01-01T23:30:00", "2026-01-02T00:15:30"),
                    entry("2026-01-03T12:00:00", "2026-01-03T12:00:00"),
                ],
                duration=True,
            )
        self.assertEqual(result["data"][0]["y"], [30, 15.5, 0])
        self.assertEqual(result["layout"]["yaxis"]["title"]["text"], "Minutes")

    def test_duration_uses_real_elapsed_time_across_dst(self):
        with timezone.override("America/New_York"):
            result = events.custom_activities(
                [
                    entry("2026-11-01T05:45:00", "2026-11-01T06:15:00"),
                ],
                duration=True,
            )
            spring = events.custom_activities(
                [
                    entry("2026-03-08T05:00:00", "2026-03-09T04:00:00"),
                ],
                duration=True,
            )
        self.assertEqual(result["data"][0]["y"], [30])
        self.assertEqual(spring["data"][0]["y"], [23 * 60])

    def test_catalog_permissions_and_queries(self):
        user = Mock(is_active=True)
        user.has_perms.return_value = True
        child = object()
        query = Mock()
        query.select_related.return_value.order_by.return_value = []
        with (
            patch.object(services, "access_expired", return_value=False),
            patch.object(
                services.models.Child.objects, "get", return_value=child
            ) as lookup,
        ):
            with patch.object(
                services.ActivityEntry.objects, "filter", return_value=query
            ) as rows:
                for report_id in (
                    "custom-activities-count",
                    "custom-activities-duration",
                ):
                    self.assertEqual(
                        services.report_data(user, 7, report_id)["data"], []
                    )
                rows.assert_called_with(child=child, ended_at__isnull=False)
                user.has_perms.assert_called_with(
                    ("core.view_child", "custom_activities.view_activityentry")
                )
            with patch.object(
                services.models.Incident.objects, "filter", return_value=query
            ) as rows:
                self.assertEqual(
                    services.report_data(user, 7, "incidents-daily")["data"], []
                )
                rows.assert_called_once_with(child=child)
            lookup.reset_mock()
            user.has_perms.return_value = False
            for report_id in ("incidents-daily", "custom-activities-count"):
                with self.assertRaises(PermissionDenied):
                    services.report_data(user, 7, report_id)
            lookup.assert_not_called()

    def test_report_names_follow_active_language(self):
        from dashboard.workspace.i18n import messages

        with translation.override("pt-br"):
            self.assertEqual(messages()["Incidents"], "Intercorrências")
            self.assertEqual(
                str(REPORTS["incidents-daily"].label),
                "Intercorrências por situação e dia",
            )
        with translation.override("en"):
            self.assertEqual(
                str(REPORTS["custom-activities-count"].label),
                "Daily completed activities",
            )
