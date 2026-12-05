from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase, RequestFactory
from ninja.errors import HttpError
from careplans import treatment_management as service
from careplans.administrations import signature, schedule_values, DoseConflict
from careplans.models import MedicationTreatment
from core.medications.domain.treatment_mode import validate_mode, alert_origin
from api_v2 import treatment_management as api
from .test_calendar_unit import NOW
from django import forms
from careplans.forms import MedicationTreatmentForm
from careplans import queries
from core.models import Child


class TreatmentManagementUnits(SimpleTestCase):
    def test_manual_form_and_reactivation_save(self):
        form = MedicationTreatmentForm(data={"schedule_mode": "manual"})
        self.assertFalse(form.fields["start"].required)
        for end in (None, NOW):
            values = {"schedule_mode": "manual", "time_zone": "UTC", "end": end}
            with (
                patch.object(forms.ModelForm, "clean", return_value=values),
                patch.object(form, "add_error") as error,
            ):
                form.clean()
                self.assertEqual(values["start"], NOW)
                self.assertEqual(error.called, end is not None)
        form.initial["cancelled"] = True
        form.save_m2m = Mock()
        with patch.object(forms.ModelForm, "save", return_value=self.row):
            self.assertIs(form.save(commit=False), self.row)
            self.row.save.assert_not_called()
            form.save()
            self.row.save.assert_called_once()
            form.save_m2m.assert_called_once()
        self.assertEqual(self.row.alerts_started_at, NOW)

    def test_manual_treatment_never_generates_occurrences(self):
        with (
            patch.object(queries, "require_active"),
            patch.object(queries.CalendarEvent.objects, "filter") as events,
            patch.object(queries.MedicationTreatment.objects, "filter") as treatments,
            patch.object(queries.DoseAdministration.objects, "filter") as outcomes,
        ):
            events.return_value.select_related.return_value.order_by.return_value = []
            treatments.return_value.select_related.return_value = [self.row]
            outcomes.return_value.select_related.return_value = []
            self.assertEqual(queries.upcoming(self.user, now=NOW)["doses"], [])
            self.row.schedule_mode = "when_needed"
            self.row.interval_minutes = 60
            self.row.start = NOW - timedelta(hours=2)
            self.row.child = Child(first_name="Test")
            doses = queries.upcoming(self.user, now=NOW)["doses"]
            self.assertTrue(doses)
            self.assertTrue(all(dose["at"] >= NOW.isoformat() for dose in doses))
            self.assertTrue(all(dose["as_needed"] for dose in doses))

    def setUp(self):
        self.user = Mock(pk=1)
        self.user.has_perm.return_value = True
        self.row = MedicationTreatment(
            pk=1,
            child_id=1,
            name="Test",
            dosage=1,
            dosage_unit="ml",
            schedule_mode="manual",
            start=NOW,
            time_zone="UTC",
        )
        self.row.save = Mock()
        patches = [
            patch.object(service, "require_active"),
            patch.object(service.timezone, "now", return_value=NOW),
            patch.object(service.MedicationTreatment.objects, "select_for_update"),
            patch.object(service.DoseAdministration.objects, "filter"),
            patch.object(service.Medication.objects, "create"),
            patch.object(service.DoseAdministration.objects, "create"),
        ]
        (
            self.active,
            self.clock,
            self.lock,
            self.outcomes,
            self.medication,
            self.created,
        ) = [p.start() for p in patches]
        for p in patches:
            self.addCleanup(p.stop)
        self.lock.return_value.get.return_value = self.row
        self.outcomes.return_value.select_related.return_value.first.return_value = None
        self.key = uuid4()
        self.outcome = SimpleNamespace(
            treatment_id=1,
            recorded_by_id=1,
            unscheduled=True,
            time_mode="now",
            medication_id=9,
            medication=SimpleNamespace(time=NOW),
            recorded_at=NOW,
            status="given",
        )
        self.created.return_value = self.outcome

    def record(self, **changes):
        args = dict(
            user=self.user,
            treatment_id=1,
            expected_signature=signature(self.row),
            request_key=self.key,
            time_mode="now",
        )
        return service.record.__wrapped__(**(args | changes))

    def test_domain_modes_and_origins(self):
        for args in [
            ("scheduled", 60, ""),
            ("manual", None, ""),
            ("when_needed", 60, ""),
        ]:
            validate_mode(*args)
        for args in [
            ("bad", None, ""),
            ("manual", 60, ""),
            ("manual", None, "08:00"),
            ("when_needed", None, ""),
            ("when_needed", 60, "08:00"),
        ]:
            with self.assertRaises(ValueError):
                validate_mode(*args)
        self.assertEqual(alert_origin(NOW, None), NOW)
        self.assertEqual(alert_origin(NOW, NOW - timedelta(hours=1)), NOW)
        self.row.alerts_started_at = NOW + timedelta(hours=1)
        self.assertEqual(schedule_values(self.row)["start"], self.row.alerts_started_at)

    def test_list_permissions_and_scope(self):
        with patch.object(service.MedicationTreatment.objects, "all") as query:
            query.return_value.order_by.return_value = [self.row]
            query.return_value.filter.return_value.order_by.return_value = [self.row]
            self.assertTrue(service.treatments(self.user)["items"][0]["can_record"])
            self.assertTrue(service.treatments(self.user, 1)["can_add"])
            query.return_value.filter.assert_called_once_with(child_id=1)
        self.row.end = NOW + timedelta(days=1)
        self.assertIsNotNone(service.describe(self.user, self.row)["end"])
        self.user.has_perm.return_value = False
        with self.assertRaises(PermissionDenied):
            service.treatments(self.user)

    def test_activation_idempotence_conflict_and_expiration(self):
        activate = service.activate.__wrapped__
        self.assertTrue(activate(self.user, 1, True, "old")["active"])
        self.row.save.assert_not_called()
        with self.assertRaises(DoseConflict):
            activate(self.user, 1, False, "old")
        self.assertFalse(activate(self.user, 1, False, signature(self.row))["active"])
        self.row.end = NOW
        with self.assertRaises(ValidationError):
            activate(self.user, 1, True, signature(self.row))
        self.row.end = None
        self.assertTrue(activate(self.user, 1, True, signature(self.row))["active"])
        self.assertEqual(self.row.alerts_started_at, NOW)

    def test_record_now_explicit_replay_and_invalid_input(self):
        self.assertEqual(self.record()["medication_id"], 9)
        self.assertTrue(self.created.call_args.kwargs["unscheduled"])
        for at in [NOW.isoformat(), NOW.replace(tzinfo=None).isoformat()]:
            self.record(time_mode="explicit", taken_at=at)
        for args in [
            dict(time_mode="bad"),
            dict(time_mode="explicit"),
            dict(taken_at="bad"),
            dict(taken_at=NOW.isoformat()),
            dict(time_mode="explicit", taken_at=(NOW + timedelta(days=1)).isoformat()),
        ]:
            with self.assertRaises(ValidationError):
                self.record(**args)
        self.row.end = NOW
        with self.assertRaises(ValidationError):
            self.record()
        self.row.end = None
        self.outcomes.return_value.select_related.return_value.first.return_value = (
            self.outcome
        )
        self.assertEqual(self.record()["medication_id"], 9)
        self.outcome.recorded_by_id = 2
        with self.assertRaises(DoseConflict):
            self.record()
        self.outcome.recorded_by_id = 1
        self.outcome.time_mode = "explicit"
        with self.assertRaises(DoseConflict):
            self.record(
                time_mode="explicit", taken_at=(NOW - timedelta(hours=1)).isoformat()
            )

    def test_record_guard_and_transport(self):
        for mode, cancelled in [("scheduled", False), ("manual", True)]:
            self.row.schedule_mode, self.row.cancelled = mode, cancelled
            with self.assertRaises(DoseConflict):
                self.record()
        self.row.schedule_mode, self.row.cancelled = "manual", False
        with self.assertRaises(DoseConflict):
            self.record(expected_signature="old")
        self.user.has_perm.side_effect = lambda p: p != "core.view_medication"
        with self.assertRaises(PermissionDenied):
            self.record()
        request = RequestFactory().get("/")
        request.user = self.user
        with patch.object(api.service, "treatments", return_value={"items": []}):
            self.assertEqual(api.list_view(request), {"items": []})
        with patch.object(api.service, "activate", return_value={"active": False}):
            self.assertEqual(
                api.activation_view.__wrapped__(
                    request,
                    1,
                    api.ActivationInput(active=False, expected_signature="x"),
                ),
                {"active": False},
            )
        with patch.object(api.service, "record", return_value={"medication_id": 9}):
            self.assertEqual(
                api.record_view.__wrapped__(
                    request,
                    1,
                    api.RecordInput(
                        expected_signature="x", request_key=self.key, time_mode="now"
                    ),
                ),
                {"medication_id": 9},
            )
        with self.assertRaises(HttpError):
            api.invoke(Mock(side_effect=DoseConflict("changed")))
