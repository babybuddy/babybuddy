"""Medication reporting uses the same confirmations as the treatment calendar."""

from datetime import datetime, timezone as dt_timezone
from decimal import Decimal
from types import SimpleNamespace as Row
from unittest.mock import Mock, patch
from django.test import SimpleTestCase
from django.utils import timezone
from reports.medication_care import medication_history, report_medications
from reports import services


def medication(pk, hour, name="A", unit="mg"):
    return Row(
        pk=pk,
        time=datetime(2026, 1, 1, hour, tzinfo=dt_timezone.utc),
        name=name,
        dosage=Decimal("2.5000"),
        dosage_unit=unit,
        get_dosage_unit_display=lambda: unit,
    )


class MedicationReportTests(SimpleTestCase):
    def test_manual_administration_has_no_scheduled_time(self):
        groups = medication_history(
            [medication(1, 8)],
            [
                Row(
                    medication_id=1,
                    treatment_id=2,
                    unscheduled=True,
                    scheduled_at=datetime(2026, 1, 1, 8, tzinfo=dt_timezone.utc),
                )
            ],
        )
        self.assertIsNone(groups[0]["records"][0]["scheduled_at"])
        self.assertEqual(groups[0]["treatment_id"], 2)

    def test_separates_treatments_drugs_and_units_and_links_actual_to_scheduled_time(
        self,
    ):
        records = [
            medication(4, 18),
            medication(2, 12),
            medication(1, 8),
            medication(3, 14, "B"),
            medication(5, 20, "A", "ml"),
            medication(6, 21),
        ]
        links = [
            Row(
                medication_id=1,
                treatment_id=7,
                scheduled_at=datetime(2026, 1, 1, 7, tzinfo=dt_timezone.utc),
            ),
            Row(
                medication_id=2,
                treatment_id=7,
                scheduled_at=datetime(2026, 1, 1, 11, tzinfo=dt_timezone.utc),
            ),
            Row(
                medication_id=6,
                treatment_id=8,
                scheduled_at=datetime(2026, 1, 1, 20, tzinfo=dt_timezone.utc),
            ),
        ]
        with timezone.override("America/Sao_Paulo"):
            groups = medication_history(records, links)
        self.assertEqual(len(groups), 5)
        self.assertEqual(groups[0]["treatment_id"], 7)
        first, second = groups[0]["records"]
        self.assertEqual(first["at"], "2026-01-01T05:00:00-03:00")
        self.assertEqual(first["scheduled_at"], "2026-01-01T04:00:00-03:00")
        self.assertEqual(first["dosage"], "2.5000")
        self.assertIsNone(first["interval_seconds"])
        self.assertEqual(second["interval_seconds"], 14400)
        self.assertEqual(second["previous_at"], first["at"])
        self.assertNotIn("timestamp", first)
        self.assertEqual(medication_history([], []), [])

    def test_permission_hides_treatment_details_and_service_uses_new_workflow(self):
        for access in [True, False]:
            user = Mock(is_active=True)
            user.has_perm.return_value = access
            with patch(
                "reports.medication_care.DoseAdministration.objects.filter"
            ) as query:
                query.return_value.select_related.return_value = []
                result = report_medications(user, [medication(1, 8)])
            self.assertEqual(result["treatment_access"], access)
            if access:
                query.assert_called_once_with(medication_id__in=[1])
            else:
                query.assert_not_called()
        with (
            patch.object(services, "access_expired", return_value=False),
            patch.object(services.models.Child.objects, "get"),
            patch.object(
                services.models.Medication.objects, "filter", return_value=[]
            ) as query,
            patch.object(
                services,
                "report_medications",
                return_value={"data": [], "layout": {}, "medications": []},
            ) as report,
        ):
            self.assertEqual(
                services.report_data(user, 1, "medication-frequency")["medications"], []
            )
            report.assert_called_once_with(user, [])
