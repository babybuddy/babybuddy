"""Database, routing, CSRF and actual PDF integration, separate from unit coverage."""

from datetime import timedelta
from tempfile import TemporaryDirectory
from io import BytesIO
from django.test import TestCase, Client, override_settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.utils import timezone
from pypdf import PdfReader
from core.models import Child, Bath, Sleep, Weight
from reports.models import PDFReport
from reports.pdf.service import generate_report, dispatch_pending


class PdfIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "pdf-test", password="test"
        )
        self.child = Child.objects.create(
            first_name="Synthetic PDF", birth_date="2026-01-01"
        )
        self.now = timezone.now()
        Bath.objects.create(child=self.child, time=self.now, notes="Synthetic bath")
        Sleep.objects.create(
            child=self.child,
            start=self.now - timedelta(hours=3),
            end=self.now - timedelta(hours=1),
        )
        Weight.objects.create(
            child=self.child, date=self.now.date(), weight=4, unit="kg"
        )
        self.payload = {
            "child_id": self.child.id,
            "days": 7,
            "end_date": self.now.date().isoformat(),
        }
        self.client.force_login(self.user)

    @override_settings(CELERY_ENABLED=True)
    def test_full_generation_private_download_and_durable_dispatch(self):
        result = self.client.post(
            "/api/v2/pdf-reports/", self.payload, content_type="application/json"
        )
        self.assertEqual(result.status_code, 200, result.content)
        report_id = result.json()["id"]
        report = PDFReport.objects.get(pk=report_id)
        self.assertEqual(report.status, "queued")
        sent = []
        dispatch_pending(sent.append)
        self.assertEqual(sent, [report_id])
        dispatch_pending(sent.append)
        self.assertEqual(sent, [report_id])
        with (
            TemporaryDirectory() as directory,
            override_settings(PDF_REPORT_ROOT=directory),
        ):
            generate_report(report_id)
            report.refresh_from_db()
            self.assertEqual(report.status, "ready")
            first_name = report.file_name
            generate_report(report_id)
            report.refresh_from_db()
            self.assertEqual(report.file_name, first_name)
            response = self.client.get(f"/api/v2/pdf-reports/{report_id}/download/")
            self.assertEqual(response.status_code, 200)
            content = b"".join(response.streaming_content)
            text = " ".join(
                page.extract_text() for page in PdfReader(BytesIO(content)).pages
            )
            self.assertIn("Synthetic PDF", text)
            self.assertIn("Synthetic bath", text)
            other = get_user_model().objects.create_superuser(
                "other-pdf", password="test"
            )
            self.client.force_login(other)
            self.assertEqual(
                self.client.get(
                    f"/api/v2/pdf-reports/{report_id}/download/"
                ).status_code,
                404,
            )
            self.assertEqual(
                self.client.get(
                    f"/api/v2/pdf-reports/?child_id={self.child.id}"
                ).json()["reports"],
                [],
            )

    def test_validation_disabled_auth_csrf_and_revoked_permissions(self):
        self.client.logout()
        self.assertEqual(
            self.client.get("/api/v2/pdf-reports/?child_id=1").status_code, 401
        )
        self.client.force_login(self.user)
        with override_settings(CELERY_ENABLED=False):
            self.assertEqual(
                self.client.post(
                    "/api/v2/pdf-reports/",
                    self.payload,
                    content_type="application/json",
                ).status_code,
                400,
            )
        self.assertEqual(
            self.client.post(
                "/api/v2/pdf-reports/",
                {**self.payload, "days": 366},
                content_type="application/json",
            ).status_code,
            422,
        )
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(
            client.post(
                "/api/v2/pdf-reports/", self.payload, content_type="application/json"
            ).status_code,
            403,
        )
        reader = get_user_model().objects.create_user("pdf-reader")
        reader.user_permissions.add(
            Permission.objects.get(codename="view_child"),
            Permission.objects.get(codename="view_bath"),
        )
        self.client.force_login(reader)
        result = self.client.post(
            "/api/v2/pdf-reports/", self.payload, content_type="application/json"
        )
        self.assertEqual(result.status_code, 200, result.content)
        report = PDFReport.objects.get(pk=result.json()["id"])
        self.assertEqual({r["kind"] for r in report.snapshot["records"]}, {"Baths"})
        reader.user_permissions.clear()
        generate_report(report.id)
        report.refresh_from_db()
        self.assertEqual(report.status, "failed")
        self.assertEqual(
            self.client.get(f"/api/v2/pdf-reports/{report.id}/download/").status_code,
            403,
        )

    def test_who_charts_and_snapshot_use_real_reference_data(self):
        from core.models import Height, HeadCircumference
        from reports.references import bundled_reference
        from reports.pdf.queries import snapshot

        self.child.refresh_from_db()
        self.child.birth_date = self.now.date() - timedelta(days=29)
        self.child.sex = "girl"
        self.child.save()
        Height.objects.create(
            child=self.child, date=self.now.date(), height=50, unit="cm"
        )
        HeadCircumference.objects.create(
            child=self.child, date=self.now.date(), head_circumference=35, unit="cm"
        )
        for kind in ("bmi", "weight", "height", "head-circumference"):
            response = self.client.get(
                f"/api/v2/measurements/growth/{kind}/?child_id={self.child.pk}"
            )
            self.assertEqual(response.status_code, 200, response.content)
            data = response.json()
            self.assertEqual(len(data["data"]), 6)
            self.assertEqual(data["data"][3]["name"], "P50")
            self.assertFalse(data["reference_missing"])
        data, _permissions = snapshot(self.user, self.child, 7, self.now.date(), "UTC")
        self.assertEqual(
            set(data["growth"]),
            {"Weight", "Height", "Head Circumference", "Estimated BMI"},
        )
        self.assertTrue(all(len(curves) == 5 for curves in data["growth"].values()))
        for sex, median in [("boy", 13.407), ("girl", 13.336)]:
            rows = bundled_reference("bmi", sex)
            self.assertEqual(len(rows), 1857)
            self.assertEqual(rows[0]["P50"], median)
            self.assertEqual(rows[-1]["age"], 1856)
            self.assertTrue(
                all(r["P3"] < r["P15"] < r["P50"] < r["P85"] < r["P97"] for r in rows)
            )
        reader = get_user_model().objects.create_user("growth-reader")
        reader.user_permissions.add(Permission.objects.get(codename="view_child"))
        self.client.force_login(reader)
        self.assertEqual(
            self.client.get(
                f"/api/v2/measurements/growth/bmi/?child_id={self.child.pk}"
            ).status_code,
            403,
        )
