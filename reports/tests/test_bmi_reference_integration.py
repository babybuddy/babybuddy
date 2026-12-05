"""Exercise the report endpoint with bundled reference tables and real records."""

from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase
from core.models import Child, Weight, Height, BMI


class BMIReferenceIntegrationTests(TestCase):
    def test_curves_and_observations_with_reference_controls(self):
        user = get_user_model().objects.create_superuser(
            "bmi-reference", password="test"
        )
        child = Child.objects.create(
            first_name="Reference", birth_date=date(2026, 11, 1), sex="girl"
        )
        Weight.objects.create(
            child=child, date=date(2026, 11, 24), weight=3.1, unit="kg"
        )
        Height.objects.create(
            child=child, date=date(2026, 11, 24), height=48, unit="cm"
        )
        BMI.objects.create(child=child, date=date(2026, 11, 24), bmi=13.4)
        self.client.force_login(user)
        url = f"/api/v2/reports/bmi/?child_id={child.pk}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["reference_sex"], "girl")
        self.assertEqual(
            [r["name"] for r in data["data"]][-5:], ["P3", "P15", "P50", "P85", "P97"]
        )
        self.assertEqual(len(data["data"]), 7)
        self.assertEqual(data["data"][1]["y"][0], round(3.1 / 0.48**2, 2))
        off = self.client.get(url + "&reference=off").json()
        self.assertEqual(len(off["data"]), 2)
        boys = self.client.get(url + "&reference=boy").json()
        self.assertNotEqual(boys["data"][-3]["y"], data["data"][-3]["y"])
        child.sex = ""
        child.save()
        missing = self.client.get(url).json()
        self.assertTrue(missing["reference_missing"])
        self.assertEqual(len(missing["data"]), 2)
