"""Real treatment confirmations appear once in authenticated report responses."""

from datetime import datetime, timezone
from uuid import uuid4
from django.contrib.auth import get_user_model
from django.test import TestCase
from core.models import Child, Medication
from careplans.models import MedicationTreatment, DoseAdministration


class MedicationReportsIntegrationTests(TestCase):
    def test_reports_link_the_calendar_confirmation_and_keep_standalone_records(self):
        user = get_user_model().objects.create_superuser(
            "report-user", "report@example.invalid", "test-only"
        )
        self.client.force_login(user)
        child = Child.objects.create(first_name="Test", birth_date="2026-01-01")
        start = datetime(2026, 1, 2, 8, tzinfo=timezone.utc)
        treatment = MedicationTreatment.objects.create(
            child=child,
            name="A",
            dosage=2,
            dosage_unit="mg",
            start=start,
            interval_minutes=480,
            time_zone="UTC",
        )
        medication = Medication.objects.create(
            child=child, name="A", dosage=2, dosage_unit="mg", time=start
        )
        DoseAdministration.objects.create(
            treatment=treatment,
            medication=medication,
            scheduled_at=start,
            recorded_by=user,
            request_key=uuid4(),
            time_mode="explicit",
        )
        Medication.objects.create(
            child=child, name="A", dosage=2, dosage_unit="mg", time=start
        )
        response = self.client.get(
            f"/api/v2/reports/medication-frequency/?child_id={child.pk}"
        )
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(len(data["medications"]), 2)
        self.assertEqual(data["medications"][0]["treatment_id"], treatment.pk)
        self.assertEqual(data["medications"][0]["records"][0]["id"], medication.pk)
        self.assertIsNotNone(data["medications"][0]["records"][0]["scheduled_at"])
        self.assertIsNone(data["medications"][1]["treatment_id"])
        self.assertIsNone(data["medications"][1]["records"][0]["interval_seconds"])
        self.client.logout()
        self.assertEqual(
            self.client.get(
                f"/api/v2/reports/medication-frequency/?child_id={child.pk}"
            ).status_code,
            401,
        )
