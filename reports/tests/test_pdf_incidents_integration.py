"""Incident history integration, separate from unit coverage."""

from datetime import date, datetime, timedelta, timezone
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from core.models import Child, Incident, IncidentType
from reports.pdf.queries import snapshot
from reports.pdf.domain import summarize
from reports.pdf.render import report_html


class IncidentPdfIntegrationTests(TestCase):
    def test_child_period_permissions_and_complete_history(self):
        user = get_user_model().objects.create_superuser("incident-pdf", password=None)
        child = Child.objects.create(first_name="PDF test", birth_date="2026-01-01")
        other = Child.objects.create(first_name="Other", birth_date="2026-01-01")
        situation = IncidentType.objects.create(name="Example situation")
        start = datetime(2026, 12, 1, 3, 15, tzinfo=timezone.utc)
        for i in range(7):
            Incident.objects.create(
                child=child,
                situation=situation,
                time=start + timedelta(days=i),
                intensity="moderate" if i else "",
                notes=f"Record {i}",
            )
        Incident.objects.create(
            child=other, situation=situation, time=start, notes="Other child note"
        )
        Incident.objects.create(
            child=child,
            situation=situation,
            time=start - timedelta(days=1),
            notes="Outside period",
        )
        data, permissions = snapshot(
            user, child, 7, date(2026, 12, 7), "America/Sao_Paulo"
        )
        incidents = [r for r in data["records"] if r["kind"] == "Incidents"]
        self.assertEqual(len(incidents), 7)
        self.assertEqual(incidents[0]["incident"]["at"], "2026-12-01T00:15:00-03:00")
        html = report_html(data, summarize(data))
        self.assertIn("Record 0", html)
        self.assertIn("Record 6", html)
        self.assertNotIn("Other child note", html)
        self.assertNotIn("Outside period", html)
        self.assertIn("core.view_incident", permissions)
        user.is_superuser = False
        user.save()
        user.user_permissions.add(
            Permission.objects.get(
                codename="view_child", content_type__app_label="core"
            )
        )
        user = get_user_model().objects.get(pk=user.pk)
        hidden, permissions = snapshot(
            user, child, 7, date(2026, 12, 7), "America/Sao_Paulo"
        )
        self.assertEqual(hidden["records"], [])
        self.assertNotIn("core.view_incident", permissions)
