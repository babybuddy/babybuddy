from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4
from django.core.exceptions import ValidationError
from django.test import RequestFactory
from ninja.errors import HttpError
from careplans.tests.test_calendar_unit import ConfirmationUnits, CalendarUnits, NOW
from careplans import administrations as service, queries
from core.models import Child
from api_v2 import upcoming as api


class SkipUnits(ConfirmationUnits):
    def test_skip_and_retry_do_not_create_medication(self):
        self.outcome.status = "skipped"
        self.outcome.medication_id = None
        self.outcome.medication = None
        result = self.confirm(status="skipped")
        self.assertEqual(result["status"], "skipped")
        self.assertIsNone(result["taken_at"])
        self.medications.assert_not_called()
        self.assertIsNone(self.created.call_args.kwargs["medication"])
        self.outcomes.return_value.select_related.return_value.first.return_value = (
            self.outcome
        )
        self.assertEqual(self.confirm(status="skipped"), result)
        self.assertEqual(self.created.call_count, 1)
        with self.assertRaises(service.DoseConflict):
            self.confirm()
        with self.assertRaises(service.DoseConflict):
            self.confirm(status="skipped", request_key=uuid4())
        self.outcome.status = "given"
        with self.assertRaises(service.DoseConflict):
            self.confirm(status="skipped")

    def test_invalid_skip_and_transport(self):
        for values in [
            dict(status="invalid"),
            dict(status="skipped", time_mode="explicit", taken_at=NOW.isoformat()),
        ]:
            with self.assertRaises(ValidationError):
                self.confirm(**values)
        request = RequestFactory().post("/")
        request.user = self.user
        payload = api.SkipInput(
            scheduled_at=NOW, expected_signature="v", request_key=self.key
        )
        with patch.object(
            api, "confirm_dose", return_value={"status": "skipped"}
        ) as write:
            self.assertEqual(
                api.skip_view.__wrapped__(request, 1, payload), {"status": "skipped"}
            )
            self.assertEqual(write.call_args.kwargs["status"], "skipped")
            write.side_effect = service.DoseConflict("Changed")
            with self.assertRaises(HttpError) as error:
                api.skip_view.__wrapped__(request, 1, payload)
            self.assertEqual(error.exception.status_code, 409)

    def test_skip_projection_preserves_history(self):
        self.treatment.child = Child(pk=1, first_name="Baby")
        outcome = SimpleNamespace(
            status="skipped",
            unscheduled=False,
            treatment_id=1,
            treatment=self.treatment,
            scheduled_at=NOW,
            medication=None,
            recorded_at=NOW,
        )
        with (
            patch.object(queries, "require_active"),
            patch.object(queries.DoseAdministration.objects, "filter") as outcomes,
            patch.object(queries.MedicationTreatment.objects, "filter") as treatments,
            patch.object(queries.CalendarEvent.objects, "filter") as events,
        ):
            outcomes.return_value.select_related.return_value = [outcome]
            treatments.return_value.select_related.return_value = []
            events.return_value.select_related.return_value.order_by.return_value = []
            result = queries.upcoming(self.user, 1, NOW)
        row = result["doses"][0]
        self.assertEqual(row["status"], "skipped")
        self.assertEqual(row["skipped_at"], NOW.isoformat())
        self.assertIsNone(row["taken_at"])
        self.assertIsNone(row["medication_id"])
        self.assertFalse(row["can_confirm"])
        self.assertIn("#/calendar", row["href"])

    def test_status_translation(self):
        from django.utils.translation import override
        from dashboard.workspace.i18n import messages

        with override("pt-BR"):
            self.assertEqual(messages()["Not given"], "Não dada")
