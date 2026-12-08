"""Real ORM and API contracts, separate from unit coverage."""

from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from core.models import Child, Weight, Height, Feeding
from reports.pdf.queries import snapshot


class CareAnalysisIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "analysis", password="test"
        )
        self.child = Child.objects.create(
            first_name="Synthetic", birth_date="2026-01-01"
        )
        self.other = Child.objects.create(first_name="Other", birth_date="2026-01-01")
        self.now = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)
        for child in (self.child, self.other):
            for day, value in [(date(2026, 11, 1), 5), (date(2026, 12, 1), 6)]:
                Weight.objects.create(child=child, date=day, weight=value, unit="kg")
                Height.objects.create(
                    child=child, date=day, height=50 + value, unit="cm"
                )
        for index in range(18):
            end = self.now - timedelta(hours=index)
            Feeding.objects.create(
                child=self.child,
                start=end - timedelta(minutes=10 if index else 20),
                end=end,
                type="breast milk",
                method="left breast",
            )
        Feeding.objects.create(
            child=self.other,
            start=self.now - timedelta(hours=1),
            end=self.now,
            type="breast milk",
            method="left breast",
        )
        Feeding.objects.create(
            child=self.child,
            start=self.now,
            end=self.now + timedelta(hours=1),
            type="breast milk",
            method="left breast",
        )
        self.client.force_login(self.user)

    def test_api_reports_feeding_and_pdf_share_values(self):
        with patch("reports.care_analysis_queries.timezone.now", return_value=self.now):
            response = self.client.get(
                "/api/v2/care-insights/",
                {"child_id": self.child.pk, "end_date": "2026-12-04"},
            )
            self.assertEqual(response.status_code, 200)
            sections = response.json()["sections"]
            self.assertEqual(len(sections), 4)
            self.assertIn("100", sections[2]["paragraphs"][2])
            self.assertIn("17", sections[2]["paragraphs"][2])
            report = self.client.get(
                "/api/v2/reports/weight/", {"child_id": self.child.pk}
            )
            self.assertEqual(report.status_code, 200)
            self.assertEqual(report.json()["insights"][0], sections[0])
            food = self.client.get(
                "/api/v2/feeding-summary/", {"child_id": self.child.pk}
            )
            self.assertEqual(food.json()["insights"][0], sections[2])
            pdf, permissions = snapshot(
                self.user, self.child, 7, self.now.date(), "UTC"
            )
            self.assertEqual(pdf["insights"][:2], sections[:2])
            self.assertEqual(pdf["insights"][3:], sections[3:])
            printed, screen = pdf["insights"][2], sections[2]
            self.assertEqual(printed["metrics"][0]["value"], "20 min")
            self.assertEqual(screen["metrics"][0]["value"], "20.0 min")
            self.assertEqual(printed["paragraphs"][2], screen["paragraphs"][2])
            for key in ("status", "position", "label", "description"):
                self.assertEqual(printed["comparison"][key], screen["comparison"][key])
            self.assertTrue(
                {"core.view_weight", "core.view_height", "core.view_feeding"}
                <= set(permissions)
            )
            earlier = self.client.get(
                "/api/v2/care-insights/",
                {"child_id": self.child.pk, "end_date": "2026-11-15"},
            )
            self.assertIn("two valid", earlier.json()["sections"][0]["paragraphs"][0])
            self.assertIn(
                "No completed", earlier.json()["sections"][2]["paragraphs"][0]
            )

    def test_weight_report_estimate_needs_no_diaper_access_or_stock(self):
        Weight.objects.filter(child=self.child).delete()
        for at, value in [(date(2026, 11, 27), 3.2), (date(2026, 12, 3), 3.45)]:
            Weight.objects.create(child=self.child, date=at, weight=value, unit="kg")
        user = get_user_model().objects.create_user("weight-reader")
        user.user_permissions.add(
            *Permission.objects.filter(
                content_type__app_label="core",
                codename__in=["view_child", "view_weight"],
            )
        )
        self.client.force_login(user)
        with patch(
            "reports.services.timezone.localdate", return_value=date(2026, 12, 5)
        ):
            response = self.client.get(
                "/api/v2/reports/weight/",
                {"child_id": self.child.pk, "reference": "off"},
            )
        self.assertEqual(response.status_code, 200)
        metrics = response.json()["insights"][0]["metrics"]
        self.assertEqual(metrics[0]["value"], "3.45 kg")
        self.assertEqual(metrics[1]["label"], "Estimated weight")
        self.assertEqual(metrics[1]["value"], "3.53 kg")
        self.assertEqual(Weight.objects.filter(child=self.child).count(), 2)
        self.assertEqual(len(response.json()["data"][0]["y"]), 2)

    def test_permissions_invalid_dates_and_missing_child(self):
        self.assertEqual(
            self.client.get("/api/v2/care-insights/", {"child_id": 999999}).status_code,
            404,
        )
        for invalid in ("bad", "9999-12-31", "1900-01-01"):
            self.assertEqual(
                self.client.get(
                    "/api/v2/care-insights/",
                    {"child_id": self.child.pk, "end_date": invalid},
                ).status_code,
                422,
            )
        user = get_user_model().objects.create_user("limited", password="test")
        self.client.force_login(user)
        self.assertEqual(
            self.client.get(
                "/api/v2/care-insights/", {"child_id": self.child.pk}
            ).status_code,
            403,
        )
        user.user_permissions.add(
            Permission.objects.get(
                codename="view_child", content_type__app_label="core"
            )
        )
        response = self.client.get(
            "/api/v2/care-insights/", {"child_id": self.child.pk}
        )
        self.assertEqual(response.json(), {"sections": []})
        self.client.logout()
        self.assertEqual(
            self.client.get(
                "/api/v2/care-insights/", {"child_id": self.child.pk}
            ).status_code,
            401,
        )

    def test_who_reference_for_single_measurement_uses_measurement_age(self):
        from core.models import WeightPercentile

        self.child.sex = "boy"
        self.child.save(update_fields=["sex"])
        response = self.client.get(
            "/api/v2/care-insights/",
            {"child_id": self.child.pk, "end_date": "2026-11-01"},
        )
        section = response.json()["sections"][0]
        self.assertEqual(len(section["metrics"]), 1)
        age = (date(2026, 11, 1) - date(2026, 1, 1)).days
        reference = WeightPercentile.objects.get(
            sex="boy", age_in_days=timedelta(days=age)
        )
        self.assertGreater(reference.p3_weight, 5)
        self.assertEqual(section["comparison"]["status"], "below")
        self.assertIn(str(age), section["comparison"]["description"])
        self.assertIn("weight-for-age", section["comparison"]["source_url"])

    def test_prior_week_boundaries_and_outliers_preserve_records(self):
        Feeding.objects.filter(child=self.child).delete()
        values = [1, 480, 540, 600, 660, 720, 780, 10000]
        for index, seconds in enumerate(values):
            end = self.now - timedelta(hours=index + 1)
            Feeding.objects.create(
                child=self.child,
                start=end - timedelta(seconds=seconds),
                end=end,
                type="breast milk",
                method="left breast",
            )
        Feeding.objects.create(
            child=self.child,
            start=self.now - timedelta(seconds=10000),
            end=self.now,
            type="breast milk",
            method="left breast",
        )
        boundary = self.now - timedelta(days=7)
        for end in [boundary, boundary - timedelta(microseconds=1)]:
            Feeding.objects.create(
                child=self.child,
                start=end - timedelta(seconds=630),
                end=end,
                type="breast milk",
                method="right breast",
            )
        count = Feeding.objects.filter(child=self.child).count()
        with patch("reports.care_analysis_queries.timezone.now", return_value=self.now):
            section = self.client.get(
                "/api/v2/care-insights/",
                {"child_id": self.child.pk, "end_date": "2026-12-04"},
            ).json()["sections"][2]
        self.assertIn(
            "7 sessions used; 2 outlier", section["comparison"]["description"]
        )
        self.assertIn("Above the central range", section["comparison"]["label"])
        self.assertEqual(section["metrics"][1]["value"], "10.5 min")
        self.assertEqual(Feeding.objects.filter(child=self.child).count(), count)
