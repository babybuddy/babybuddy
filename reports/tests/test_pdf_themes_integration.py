"""Database and actual PDF checks, separate from unit coverage."""

from datetime import timedelta
from io import BytesIO
from tempfile import TemporaryDirectory
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone
from pypdf import PdfReader
from core.models import Child, Sleep, Incident, IncidentType, Weight
from reports.models import PDFReport
from reports.pdf.service import generate_report


@override_settings(CELERY_ENABLED=True)
class ThemeIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser("themes", password=None)
        self.child = Child.objects.create(
            first_name="Theme <Child>", birth_date="2026-01-01", sex="girl"
        )
        self.end = timezone.localdate()
        now = timezone.now()
        for days, hour in ((1, 23), (2, 23), (3, 10), (4, 11), (89, 23), (91, 22)):
            start = (now - timedelta(days=days)).replace(
                hour=hour, minute=0, second=0, microsecond=0
            )
            Sleep.objects.create(
                child=self.child, start=start, end=start + timedelta(hours=1), nap=False
            )
        situation = IncidentType.objects.first()
        for n in range(35):
            Incident.objects.create(
                child=self.child,
                situation=situation,
                time=now - timedelta(days=n),
                intensity="mild",
                notes=f"incident-{n}",
            )
        Weight.objects.create(child=self.child, date=self.end, weight=5, unit="kg")
        self.client.force_login(self.user)

    def test_three_themes_annual_boundaries_and_paginated_incidents(self):
        with TemporaryDirectory() as folder, override_settings(PDF_REPORT_ROOT=folder):
            for theme, days in (("current", 7), ("blue", 365), ("pink", 180)):
                response = self.client.post(
                    "/api/v2/pdf-reports/",
                    dict(
                        child_id=self.child.pk,
                        days=days,
                        end_date=self.end.isoformat(),
                        theme=theme,
                        language="en",
                    ),
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 200, response.content)
                report = PDFReport.objects.get(pk=response.json()["id"])
                self.assertEqual(report.theme, theme)
                self.assertEqual(
                    report.snapshot["sleep_pattern"]["groups"]["night"]["count"], 3
                )
                generate_report(report.pk)
                report.refresh_from_db()
                self.assertEqual(report.status, "ready")
                download = self.client.get(f"/api/v2/pdf-reports/{report.pk}/download/")
                text = "\n".join(
                    p.extract_text()
                    for p in PdfReader(
                        BytesIO(b"".join(download.streaming_content))
                    ).pages
                )
                self.assertIn("Last 90 days", text)
                self.assertIn("WHO reference", text)
                if theme != "current":
                    self.assertIn("Little days, loving care", text)
                    self.assertIn("incident-34", text)
                    self.assertIn("incident-0", text)
            listing = self.client.get(
                f"/api/v2/pdf-reports/?child_id={self.child.pk}"
            ).json()
            self.assertEqual(listing["max_days"], 365)
            self.assertEqual(
                [r["code"] for r in listing["themes"]], ["current", "blue", "pink"]
            )
            for days in (0, 366, True, 3.5):
                response = self.client.post(
                    "/api/v2/pdf-reports/",
                    dict(
                        child_id=self.child.pk, days=days, end_date=self.end.isoformat()
                    ),
                    content_type="application/json",
                )
                self.assertEqual(response.status_code, 422)

    def test_database_guards_and_legacy_default(self):
        report = PDFReport.objects.create(
            owner=self.user,
            child=self.child,
            days=365,
            end_date=self.end,
            language="en",
            timezone="UTC",
        )
        self.assertEqual(report.theme, "current")
        for changes in (dict(days=366), dict(theme="unknown")):
            with self.assertRaises(IntegrityError), transaction.atomic():
                PDFReport.objects.filter(pk=report.pk).update(**changes)


from django.test import TransactionTestCase
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


class ThemeMigrationTests(TransactionTestCase):
    def test_existing_report_keeps_snapshot_and_gets_current_theme(self):
        user = get_user_model().objects.create_user("migration-owner")
        child = Child.objects.create(first_name="Migration", birth_date="2026-01-01")
        previous = [("reports", "0001_initial")]
        target = [("reports", "0002_pdf_themes_and_year")]
        executor = MigrationExecutor(connection)
        executor.migrate(previous)
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(target))
        old_model = executor.loader.project_state(previous).apps.get_model(
            "reports", "PDFReport"
        )
        row = old_model.objects.create(
            owner_id=user.pk,
            child_id=child.pk,
            days=90,
            end_date=timezone.localdate(),
            language="pt-br",
            timezone="UTC",
            snapshot={"preserved": "care"},
            status="ready",
            file_name="existing.pdf",
        )
        MigrationExecutor(connection).migrate(target)
        report = PDFReport.objects.get(pk=row.pk)
        self.assertEqual(report.theme, "current")
        self.assertEqual(report.snapshot, {"preserved": "care"})
        self.assertEqual(report.file_name, "existing.pdf")
