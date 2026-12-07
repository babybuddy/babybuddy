"""Database and Ninja contract checks, excluded from unit coverage."""

from datetime import date, datetime, timedelta, timezone
from django.contrib.auth import get_user_model
from django.test import TestCase
from core.models import Child, Feeding
from core.food_models import Food, FeedingFood
from reports.pdf.queries import snapshot


class FeedingSummaryIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "food-summary-test", password="test"
        )
        self.child = Child.objects.create(
            first_name="Summary test", birth_date="2026-01-01"
        )
        self.other = Child.objects.create(
            first_name="Other child", birth_date="2026-01-01"
        )
        self.at = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
        food = Food.objects.create(name="Apple", normalized_name="apple")
        for child, amount, rating in [(self.child, 80, 3), (self.other, 1000, 5)]:
            feeding = Feeding.objects.create(
                child=child,
                start=self.at,
                end=self.at,
                type="solid food",
                method="parent fed",
            )
            FeedingFood.objects.create(
                feeding=feeding,
                food=food,
                amount=amount,
                amount_kind="weight",
                rating=rating,
            )
        self.path = f"/api/v2/feeding-summary/?child_id={self.child.pk}&days=7&end_date=2026-11-30"

    def test_session_permissions_and_typed_period_validation(self):
        self.assertEqual(self.client.get(self.path).status_code, 401)
        self.client.force_login(self.user)
        response = self.client.get(self.path)
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["food_count"], 1)
        self.assertEqual(data["weight"], {"value": 80, "unit": "g"})
        self.assertEqual(data["foods"][0]["rating"], 3)
        self.assertEqual(data["leaders"]["rating"], ["Apple"])
        report = self.client.get(
            f"/api/v2/reports/feeding-foods/?child_id={self.child.pk}"
        )
        self.assertEqual(report.status_code, 200, report.content)
        self.assertIn("feeding_summary", report.json())
        self.assertEqual(
            self.client.get(self.path.replace("days=7", "days=2")).status_code, 422
        )
        self.assertEqual(
            self.client.get(self.path.replace("2026-11-30", "invalid")).status_code, 422
        )
        self.assertEqual(
            self.client.get(
                self.path.replace(f"child_id={self.child.pk}", "child_id=999999")
            ).status_code,
            404,
        )
        self.user.is_superuser = False
        self.user.save()
        self.assertEqual(self.client.get(self.path).status_code, 403)

    def test_pdf_snapshot_contains_the_same_units_foods_and_permissions(self):
        data, permissions = snapshot(
            self.user, self.child, 7, date(2026, 11, 30), "UTC"
        )
        self.assertEqual(data["feeding_summary"]["foods"][0]["name"], "Apple")
        self.assertEqual(data["feeding_summary"]["weight"]["value"], 80)
        self.assertIn("core.view_feeding", permissions)
        self.assertEqual(
            data["feeding_summary"]["breakdown"]["amounts"],
            [
                {
                    "type": "solid food",
                    "volume": None,
                    "weight": {"value": 80, "unit": "g"},
                }
            ],
        )

    def test_pdf_breast_sides_keep_bilateral_time_separate(self):
        for method, minutes in [
            ("left breast", 20),
            ("right breast", 10),
            ("both breasts", 30),
        ]:
            Feeding.objects.create(
                child=self.child,
                start=self.at,
                end=self.at + timedelta(minutes=minutes),
                type="breast milk",
                method=method,
            )
        data, _ = snapshot(self.user, self.child, 7, date(2026, 11, 30), "UTC")
        summary = data["feeding_summary"]
        self.assertEqual(summary["breast_seconds"], 3600)
        self.assertEqual(
            summary["breakdown"]["sides"],
            {
                "left breast": {"count": 1, "seconds": 1200},
                "right breast": {"count": 1, "seconds": 600},
                "both breasts": {"count": 1, "seconds": 1800},
            },
        )
