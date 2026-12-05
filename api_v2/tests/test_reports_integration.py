import json
from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from core.models import Child, Weight


class ReportsIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "report-admin", password="test"
        )
        self.child = Child.objects.create(
            first_name="Report", birth_date=date(2026, 1, 1)
        )
        self.url = f"/api/v2/reports/weight/?child_id={self.child.pk}"

    def test_session_permissions_validation_and_legacy_routes(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        reader = get_user_model().objects.create_user("report-reader")
        self.client.force_login(reader)
        self.assertEqual(self.client.get("/api/v2/reports/").status_code, 403)
        reader.user_permissions.add(Permission.objects.get(codename="view_child"))
        self.assertEqual(self.client.get("/api/v2/reports/").json(), [])
        self.assertEqual(self.client.get(self.url).status_code, 403)
        reader.user_permissions.add(Permission.objects.get(codename="view_weight"))
        self.assertEqual(len(self.client.get("/api/v2/reports/").json()), 1)
        self.assertEqual(self.client.get(self.url).json()["data"], [])
        self.assertEqual(
            self.client.get("/api/v2/reports/weight/?child_id=999999").status_code, 404
        )
        self.assertEqual(
            self.client.get("/api/v2/reports/missing/?child_id=1").status_code, 404
        )
        self.assertEqual(self.client.get("/api/v2/reports/weight/").status_code, 422)
        self.assertEqual(
            self.client.get(f"/children/{self.child.slug}/reports").status_code, 200
        )

    def test_actual_figure_and_full_catalog(self):
        self.client.force_login(self.user)
        Weight.objects.create(
            child=self.child, date=date(2026, 1, 2), weight=3.5, unit="kg"
        )
        Weight.objects.create(
            child=self.child, date=date(2026, 1, 3), weight=3.6, unit="kg"
        )
        result = self.client.get(self.url)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["data"][0]["y"], [3.5, 3.6])
        for report in self.client.get("/api/v2/reports/").json():
            response = self.client.get(
                f"/api/v2/reports/{report['id']}/?child_id={self.child.pk}"
            )
            self.assertEqual(response.status_code, 200, report["id"])

    def test_units_time_same_day_bmi_and_invalid_query_contracts(self):
        from datetime import time
        from core.models import Height

        self.client.force_login(self.user)
        for measured_time, amount in [("08:00", 4000), ("18:00", 4100)]:
            response = self.client.post(
                "/api/v2/workspace/resources/weight/",
                data={
                    "values": json.dumps(
                        {
                            "child": str(self.child.pk),
                            "date": "2026-01-02",
                            "weight": str(amount),
                            "unit": "g",
                            "measured_time": measured_time,
                        }
                    )
                },
            )
            self.assertEqual(response.status_code, 200, response.content)
        Height.objects.create(
            child=self.child, date=date(2026, 1, 2), height=50, unit="cm"
        )
        result = self.client.get(self.url).json()
        self.assertEqual(
            result["data"][0]["x"], ["2026-01-02T08:00:00", "2026-01-02T18:00:00"]
        )
        self.assertEqual(result["data"][0]["y"], [4, 4.1])
        bmi = self.client.get(f"/api/v2/reports/bmi/?child_id={self.child.pk}").json()
        self.assertEqual(bmi["data"][0]["y"], [16, 16.4])
        original = Weight.objects.order_by("pk").first()
        self.assertEqual(original.weight, 4)
        self.assertEqual(original.unit, "kg")
        self.assertEqual(original.measured_time, time(8))
        self.assertEqual(
            self.client.get(self.url + "&reference=invalid").status_code, 422
        )
        self.assertEqual(
            self.client.get(self.url + "&grouping=invalid").status_code, 422
        )
        response = self.client.post(
            "/api/v2/workspace/resources/weight/",
            data={
                "values": json.dumps(
                    {
                        "child": str(self.child.pk),
                        "date": "2026-01-02",
                        "weight": "3",
                        "unit": "invalid",
                    }
                )
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_legacy_values_remain_visible_as_unconverted_and_reference_data_is_bundled(
        self,
    ):
        from reports.references import head_reference

        self.client.force_login(self.user)
        Weight.objects.create(child=self.child, date=date(2026, 1, 2), weight=3500)
        result = self.client.get(self.url + "&reference=boy").json()
        self.assertEqual(result["data"], [])
        self.assertEqual(result["unconverted"][0]["value"], 3500)
        for sex, median in [("boy", 34.462), ("girl", 33.879)]:
            reference = head_reference(sex)
            self.assertEqual(len(reference), 1857)
            self.assertEqual(reference[0]["P50"], median)
            self.assertEqual([row["age"] for row in reference], list(range(1857)))
            self.assertTrue(
                all(
                    row["P3"] < row["P15"] < row["P50"] < row["P85"] < row["P97"]
                    for row in reference
                )
            )

    def test_temperature_input_preferences_and_explicit_database_conversion(self):
        import io
        import json
        import tempfile
        from pathlib import Path
        from django.core.management import call_command
        from core.models import Temperature, Height
        from django.utils import timezone

        self.client.force_login(self.user)
        self.user.settings.temperature_unit = "F"
        self.user.settings.length_unit = "in"
        self.user.settings.save()
        result = self.client.get("/api/v2/workspace/forms/temperature/").json()
        self.assertEqual(
            next(f for f in result["fields"] if f["name"] == "unit")["value"], "F"
        )
        result = self.client.post(
            "/api/v2/workspace/resources/temperature/",
            {
                "values": json.dumps(
                    {
                        "child": str(self.child.pk),
                        "temperature": "98.6",
                        "unit": "F",
                        "time": "2026-01-02T12:00:00",
                    }
                )
            },
        )
        self.assertEqual(result.status_code, 200, result.content)
        current = Temperature.objects.get()
        self.assertEqual((current.temperature, current.unit), (310.15, "K"))
        result = self.client.get(
            f"/api/v2/reports/temperature/?child_id={self.child.pk}"
        ).json()
        self.assertEqual(result["data"][0]["y"], [98.6])
        legacy = Temperature.objects.create(
            child=self.child, temperature=37, time=timezone.now()
        )
        Height.objects.create(child=self.child, height=50, date=date(2026, 1, 2))
        with tempfile.TemporaryDirectory() as folder:
            backup = str(Path(folder) / "backup.json")
            output = io.StringIO()
            call_command("convert_measurement_units", stdout=output)
            legacy.refresh_from_db()
            self.assertEqual((legacy.temperature, legacy.unit), (37, ""))
            self.assertFalse(Path(backup).exists())
            call_command(
                "convert_measurement_units", apply=True, backup=backup, stdout=output
            )
            legacy.refresh_from_db()
            self.assertEqual((legacy.temperature, legacy.unit), (310.15, "K"))
            self.assertEqual(Height.objects.get().unit, "cm")
            saved = json.loads(Path(backup).read_text())
            self.assertTrue(
                any(
                    row["temperature"] == 37 and row["unit"] == ""
                    for row in saved["records"]["Temperature"]
                )
            )
            call_command(
                "convert_measurement_units", apply=True, backup=backup, stdout=output
            )
            legacy.refresh_from_db()
            self.assertEqual(legacy.temperature, 310.15)
            self.assertTrue(output.getvalue().endswith("Temperature: 0\n"))
        self.user.settings.temperature_unit = "C"
        self.user.settings.save()
        result = self.client.get(
            f"/api/v2/workspace/resources/temperature/{current.pk}/"
        ).json()
        self.assertEqual(
            next(f for f in result["fields"] if f["name"] == "temperature")["value"],
            "37.0",
        )
        current.refresh_from_db()
        self.assertEqual(current.temperature, 310.15)
