"""BMI cards share permissions and cutoff rules across HTTP and PDF."""

from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.utils.translation import override
from core.models import Child, Weight, Height
from reports.pdf.queries import snapshot


class BmiCareIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("bmi-care", password="test")
        self.child = Child.objects.create(
            first_name="Synthetic", birth_date=date(2026, 11, 1), sex="girl"
        )
        Weight.objects.create(
            child=self.child, date=date(2026, 11, 20), weight=4, unit="kg"
        )
        Height.objects.create(
            child=self.child, date=date(2026, 11, 25), height=50, unit="cm"
        )
        Height.objects.create(
            child=self.child, date=date(2026, 11, 26), height=100, unit="cm"
        )
        self.client.force_login(self.user)

    def grant(self, *names):
        self.user.user_permissions.add(
            *Permission.objects.filter(
                content_type__app_label="core", codename__in=names
            )
        )

    def test_each_source_permission_is_required_and_historical_cutoff_is_respected(
        self,
    ):
        self.grant("view_child", "view_weight")
        url = f"/api/v2/care-insights/?child_id={self.child.pk}&end_date=2026-11-25"
        self.assertNotIn(
            "bmi", [s["kind"] for s in self.client.get(url).json()["sections"]]
        )
        self.grant("view_height")
        with override("en"):
            sections = self.client.get(url).json()["sections"]
            bmi = next(s for s in sections if s["kind"] == "bmi")
            self.assertIn("16", bmi["metrics"][0]["value"])
            self.assertIn("5", bmi["paragraphs"][2])
            self.assertEqual(bmi["comparison"]["status"], "within")
            user = get_user_model().objects.get(pk=self.user.pk)
            data, permissions = snapshot(user, self.child, 7, date(2026, 11, 25), "UTC")
        self.assertIn("bmi", [s["kind"] for s in data["insights"]])
        self.assertTrue({"core.view_weight", "core.view_height"} <= set(permissions))
        self.assertNotIn("core.view_bmi", permissions)
        before = self.client.get(url.replace("2026-11-25", "2026-11-20")).json()
        self.assertEqual(
            next(s for s in before["sections"] if s["kind"] == "bmi")["metrics"], []
        )
        self.user.user_permissions.remove(
            Permission.objects.get(
                content_type__app_label="core", codename="view_weight"
            )
        )
        self.assertNotIn(
            "bmi", [s["kind"] for s in self.client.get(url).json()["sections"]]
        )

    def test_bmi_report_includes_card_and_keeps_existing_chart(self):
        self.grant("view_child", "view_weight", "view_height", "view_bmi")
        result = self.client.get(
            f"/api/v2/reports/bmi/?child_id={self.child.pk}"
        ).json()
        self.assertEqual(result["insights"][0]["kind"], "bmi")
        self.assertTrue(result["data"])
        self.user.user_permissions.remove(
            Permission.objects.get(
                content_type__app_label="core", codename="view_height"
            )
        )
        result = self.client.get(
            f"/api/v2/reports/bmi/?child_id={self.child.pk}"
        ).json()
        self.assertEqual(result["insights"], [])
