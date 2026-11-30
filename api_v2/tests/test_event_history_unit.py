"""Event reports expose actual dates and elapsed durations, including DST."""

from datetime import datetime
from types import SimpleNamespace as Row
from unittest.mock import Mock, patch
from django.test import SimpleTestCase
from django.utils import timezone
from reports.event_history import intervals, pattern
from reports import services


class EventHistoryTests(SimpleTestCase):
    def test_intervals_include_both_recorded_starts_without_connecting_other_events(
        self,
    ):
        rows = [
            Row(pk=2, start=datetime.fromisoformat("2026-01-02T10:00:00+00:00")),
            Row(pk=1, start=datetime.fromisoformat("2026-01-01T14:00:00+00:00")),
        ]
        with timezone.override("UTC"):
            result = intervals(rows, True)
        self.assertEqual(result["data"][0]["y"], [20])
        self.assertIn("→", result["data"][0]["text"][0])
        self.assertEqual(result["data"][0]["x"], ["2026-01-02T10:00:00"])
        self.assertEqual(intervals([], False)["data"], [])
        for row in rows:
            row.time = row.start
        self.assertEqual(intervals(rows)["data"][0]["y"], [20])

    def test_patterns_split_at_local_midnight_and_preserve_real_elapsed_time(self):
        record = Row(
            pk=1,
            start=datetime.fromisoformat("2026-03-08T04:30:00+00:00"),
            end=datetime.fromisoformat("2026-03-08T08:30:00+00:00"),
        )
        with timezone.override("America/New_York"):
            blocks = pattern([record])["blocks"]
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0]["end_minute"], 1440)
        self.assertEqual(blocks[1]["day"], "2026-03-08")
        self.assertEqual(sum(block["duration_seconds"] for block in blocks), 14400)
        record.get_method_display = lambda: "Bottle"
        self.assertEqual(
            pattern([record], feeding=True)["blocks"][0]["label"], "Bottle"
        )
        self.assertEqual(pattern([])["blocks"], [])
        self.assertEqual(
            pattern([Row(pk=2, start=record.end, end=record.start)])["blocks"], []
        )

    def test_service_uses_event_data_for_new_visualizations(self):
        user = Mock(is_active=True)
        for key, model, method in [
            ("feeding-pattern", "Feeding", "pattern"),
            ("sleep-pattern", "Sleep", "pattern"),
            ("feeding-intervals", "Feeding", "intervals"),
            ("diaper-lifetimes", "DiaperChange", "intervals"),
        ]:
            query = Mock()
            query.order_by.return_value = []
            with (
                patch.object(services, "access_expired", return_value=False),
                patch.object(services.models.Child.objects, "get"),
                patch.object(
                    getattr(services.models, model).objects,
                    "filter",
                    return_value=query,
                ),
                patch.object(
                    services, method, return_value={"data": [], "layout": {}}
                ) as helper,
            ):
                services.report_data(user, 1, key)
                self.assertTrue(helper.called)
