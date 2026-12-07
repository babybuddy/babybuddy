"""Isolated incident snapshot and PDF presentation regressions."""

from datetime import date, datetime, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from django.test import SimpleTestCase
from django.utils.translation import override
from reports.pdf import queries
from reports.pdf.domain import summarize
from reports.pdf.incidents import incident_table
from reports.pdf.render import report_html


class IncidentPdfTests(SimpleTestCase):
    def test_all_incidents_keep_full_notes_times_and_intensity(self):
        note = "<script>Literal note</script>\n" + "Details " * 150
        records = [
            dict(
                kind="Incidents",
                day="2026-12-01",
                hour=9,
                detail=f"Incident {i}",
                incident=dict(
                    at="2026-12-01T09:15:00-03:00",
                    situation=f"Situation {i}",
                    intensity="Moderate",
                    notes=note if i == 0 else "",
                ),
            )
            for i in range(7)
        ]
        snapshot = dict(
            child="Example",
            start="2026-12-01",
            end="2026-12-07",
            days=7,
            records=records,
        )
        summary = summarize(snapshot)
        self.assertEqual(len(summary["sections"][0]["highlights"]), 7)
        with override("pt-br"):
            html = report_html(snapshot, summary)
        self.assertIn("09:15", html)
        self.assertIn("Situation 0", html)
        self.assertIn("Situation 6", html)
        self.assertIn("Moderate", html)
        self.assertIn("Details " * 150, html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("<svg", html)
        self.assertNotIn("Momentos registrados mais recentes", html)

    def test_legacy_snapshot_keeps_available_detail_without_inventing_time(self):
        with override("en"):
            self.assertEqual(incident_table([]), "")
            html = incident_table([dict(day="2026-12-01", detail="Reflux: old note")])
        self.assertIn("Reflux: old note", html)
        self.assertIn("Not specified", html)
        self.assertNotIn("00:00", html)

    def test_query_preserves_full_notes_and_local_time_with_unspecified_intensity(self):
        user = Mock(is_active=True)
        user.has_perms.side_effect = lambda permissions: list(permissions) == [
            "core.view_child"
        ]
        user.has_perm.side_effect = (
            lambda permission: permission == "core.view_incident"
        )
        row = NS(
            time=datetime(2026, 12, 2, 2, 15, tzinfo=timezone.utc),
            situation="Reflux",
            notes="Full note " * 100,
            get_intensity_display=lambda: "",
        )
        with patch.object(
            queries, "SOURCES", [("Incident", "time", "Incidents")]
        ), patch.object(queries, "models") as models, patch.object(
            queries, "access_expired", return_value=False
        ), patch.object(
            queries, "care_insights", return_value=[]
        ), patch.object(
            queries, "append_snapshot"
        ), override(
            "en"
        ):
            models.Incident.objects.filter.return_value.order_by.return_value.select_related.return_value = [
                row
            ]
            data, permissions = queries.snapshot(
                user, NS(pk=1), 7, date(2026, 12, 7), "America/Sao_Paulo"
            )
        detail = data["records"][0]["incident"]
        self.assertEqual(detail["at"], "2026-12-01T23:15:00-03:00")
        self.assertEqual(detail["notes"], row.notes)
        self.assertEqual(detail["intensity"], "Not specified")
        self.assertEqual(permissions, ["core.view_incident"])
