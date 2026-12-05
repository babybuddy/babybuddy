import json
from datetime import timedelta
from uuid import uuid4
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from core.models import Child, Medication
from careplans.models import MedicationTreatment, DoseAdministration
from careplans.administrations import signature


class TreatmentManagementIntegration(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "treatments", password="test"
        )
        self.client.force_login(self.user)
        self.child = Child.objects.create(first_name="Test", birth_date="2026-01-01")

    def post(self, path, payload):
        return self.client.post(
            "/api/v2/" + path, json.dumps(payload), content_type="application/json"
        )

    def test_manual_without_start_end_or_interval_and_repeated_records(self):
        response = self.client.post(
            "/api/v2/workspace/resources/treatments/",
            {
                "values": json.dumps(
                    {
                        "child": self.child.pk,
                        "name": "Manual",
                        "dosage": "1",
                        "dosage_unit": "ml",
                        "schedule_mode": "manual",
                        "time_zone": "UTC",
                    }
                )
            },
        )
        self.assertEqual(response.status_code, 200, response.content)
        row = MedicationTreatment.objects.get(pk=response.json()["id"])
        self.assertIsNone(row.end)
        self.assertEqual(self.client.get("/api/v2/upcoming/").json()["doses"], [])
        payload = {
            "expected_signature": signature(row),
            "request_key": str(uuid4()),
            "time_mode": "now",
        }
        path = f"treatments/{row.pk}/record/"
        first = self.post(path, payload)
        self.assertEqual(first.status_code, 200, first.content)
        self.assertEqual(self.post(path, payload).json(), first.json())
        self.assertEqual(Medication.objects.count(), 1)
        payload["request_key"] = str(uuid4())
        self.assertEqual(self.post(path, payload).status_code, 200)
        self.assertEqual(Medication.objects.count(), 2)
        doses = self.client.get("/api/v2/upcoming/").json()["doses"]
        self.assertEqual(len(doses), 2)
        self.assertTrue(all(d["unscheduled"] and not d["can_confirm"] for d in doses))
        self.assertTrue(all(o.unscheduled for o in DoseAdministration.objects.all()))

    def test_activation_preserves_start_and_excludes_inactive_period(self):
        now = timezone.now()
        row = MedicationTreatment.objects.create(
            child=self.child,
            name="Conditional",
            dosage=1,
            dosage_unit="ml",
            start=now - timedelta(days=2),
            interval_minutes=360,
            schedule_mode="when_needed",
            time_zone="UTC",
        )
        first_start = row.start
        path = f"treatments/{row.pk}/activation/"
        self.assertEqual(
            self.post(
                path, {"active": False, "expected_signature": signature(row)}
            ).status_code,
            200,
        )
        self.assertEqual(self.client.get("/api/v2/upcoming/").json()["doses"], [])
        row.refresh_from_db()
        self.assertEqual(
            self.post(
                path, {"active": True, "expected_signature": signature(row)}
            ).status_code,
            200,
        )
        row.refresh_from_db()
        self.assertEqual(row.start, first_start)
        doses = self.client.get("/api/v2/upcoming/").json()["doses"]
        self.assertTrue(doses)
        self.assertTrue(
            all(
                d["as_needed"] and d["at"] >= row.alerts_started_at.isoformat()
                for d in doses
            )
        )
        self.assertEqual(self.client.get("/api/v2/treatments/").status_code, 200)
        self.client.force_login(get_user_model().objects.create_user("readless"))
        self.assertEqual(self.client.get("/api/v2/treatments/").status_code, 403)
        self.assertEqual(
            self.post(
                path, {"active": False, "expected_signature": signature(row)}
            ).status_code,
            403,
        )
