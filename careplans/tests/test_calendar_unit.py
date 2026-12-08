from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4
from django.test import SimpleTestCase, RequestFactory
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models.deletion import ProtectedError
from ninja.errors import HttpError
from careplans import administrations as service, queries
from careplans.models import MedicationTreatment
from core.models import Child, Medication
from api_v2 import upcoming as api
from api_v2.workspace import errors

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


class ConfirmationUnits(SimpleTestCase):
    def test_manual_treatment_rejects_scheduled_confirmation(self):
        self.treatment.schedule_mode = "manual"
        with self.assertRaises(ValidationError):
            self.confirm()

    def setUp(self):
        self.user = Mock(pk=1)
        self.user.has_perm.return_value = True
        self.treatment = MedicationTreatment(
            pk=1,
            child_id=1,
            name="Medicine",
            dosage=Decimal("1.0000"),
            dosage_unit="ml",
            instructions="",
            start=NOW - timedelta(days=1),
            interval_minutes=60,
            time_zone="UTC",
        )
        self.key = uuid4()
        self.patches = [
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
            self.treatments,
            self.outcomes,
            self.medications,
            self.created,
        ) = [p.start() for p in self.patches]
        for p in self.patches:
            self.addCleanup(p.stop)
        self.treatments.return_value.get.return_value = self.treatment
        self.outcomes.return_value.select_related.return_value.first.return_value = None
        self.outcomes.return_value.exists.return_value = False
        self.medication = SimpleNamespace(pk=9, time=NOW)
        self.medications.return_value = self.medication
        self.outcome = SimpleNamespace(
            status="given",
            medication_id=9,
            medication=self.medication,
            recorded_at=NOW,
            request_key=self.key,
            recorded_by_id=1,
            time_mode="now",
        )
        self.created.return_value = self.outcome

    def confirm(self, **kwargs):
        args = dict(
            user=self.user,
            treatment_id=1,
            scheduled_at=NOW,
            expected_signature=service.signature(self.treatment),
            request_key=self.key,
            time_mode="now",
        )
        return service.confirm_dose.__wrapped__(**{**args, **kwargs})

    def test_now_explicit_timezone_and_retry(self):
        self.assertEqual(self.confirm()["medication_id"], 9)
        self.assertEqual(self.medications.call_args.kwargs["time"], NOW)
        self.assertEqual(self.created.call_args.kwargs["scheduled_at"], NOW)
        self.outcomes.return_value.select_related.return_value.first.return_value = (
            self.outcome
        )
        self.assertEqual(self.confirm()["taken_at"], NOW.isoformat())
        self.assertEqual(self.medications.call_count, 1)
        self.outcomes.return_value.select_related.return_value.first.return_value = None
        self.confirm(scheduled_at=NOW + timedelta(hours=1), confirm_early=True)
        self.assertEqual(self.medications.call_args.kwargs["time"], NOW)
        self.outcomes.return_value.select_related.return_value.first.return_value = (
            self.outcome
        )
        self.outcome.time_mode = "explicit"
        self.assertEqual(
            self.confirm(time_mode="explicit", taken_at=NOW.isoformat())[
                "medication_id"
            ],
            9,
        )
        self.outcomes.return_value.select_related.return_value.first.return_value = None
        with queries.timezone.override("America/Sao_Paulo"):
            self.confirm(time_mode="explicit", taken_at="2026-11-29T08:00:00")
        self.assertEqual(
            self.medications.call_args.kwargs["time"], NOW - timedelta(hours=1)
        )

    def test_permissions_validation_and_conflicts(self):
        self.user.has_perm.return_value = False
        with self.assertRaises(PermissionDenied):
            self.confirm()
        self.user.has_perm.return_value = True
        for kwargs in [
            {"scheduled_at": NOW.replace(tzinfo=None)},
            {"time_mode": "bad"},
            {"time_mode": "explicit"},
            {"time_mode": "explicit", "taken_at": "bad"},
            {
                "time_mode": "explicit",
                "taken_at": (NOW + timedelta(hours=1)).isoformat(),
            },
            {"scheduled_at": NOW + timedelta(hours=1)},
            {"scheduled_at": NOW - timedelta(minutes=1)},
        ]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValidationError):
                self.confirm(**kwargs)
        with self.assertRaises(service.DoseConflict):
            self.confirm(expected_signature="stale")
        self.treatment.cancelled = True
        with self.assertRaises(service.DoseConflict):
            self.confirm()
        self.treatment.cancelled = False
        self.outcomes.return_value.exists.return_value = True
        with self.assertRaises(service.DoseConflict):
            self.confirm()
        self.outcomes.return_value.exists.return_value = False
        self.outcomes.return_value.select_related.return_value.first.return_value = (
            self.outcome
        )
        with self.assertRaises(service.DoseConflict):
            self.confirm(request_key=uuid4())
        with self.assertRaises(service.DoseConflict):
            self.confirm(
                time_mode="explicit", taken_at=(NOW - timedelta(minutes=1)).isoformat()
            )
        self.medications.assert_not_called()

    def test_signature_tracks_prescription_changes(self):
        version = service.signature(self.treatment)
        self.treatment.dosage = Decimal("2")
        self.assertNotEqual(version, service.signature(self.treatment))


class CalendarUnits(SimpleTestCase):
    @patch.object(queries, "require_active")
    @patch.object(queries, "upcoming")
    def test_month_grid_cross_midnight_and_invalid_month(self, read, active):
        user = Mock()
        read.return_value = {
            "server_now": NOW.isoformat(),
            "events": [
                {
                    "id": "1",
                    "at": "2026-11-28T23:00:00+00:00",
                    "end": "2026-11-29T01:00:00+00:00",
                },
                {"id": "2", "at": "2026-11-29T12:00:00+00:00", "end": None},
            ],
            "doses": [{"id": "3", "at": NOW.isoformat()}],
        }
        with queries.timezone.override("UTC"):
            result = queries.calendar_month(user, 2026, 11, 1, NOW)
        self.assertEqual(len(result["days"]), 42)
        self.assertEqual(result["days"][0]["date"], "2026-10-26")
        day = next(d for d in result["days"] if d["date"] == "2026-11-29")
        self.assertEqual(len(day["events"]), 2)
        self.assertEqual(len(day["doses"]), 1)
        self.assertTrue(read.call_args.kwargs["overlapping"])
        for year, month in [(2026, 13), (9999, 12), (0, 1)]:
            with self.assertRaises(ValidationError):
                queries.calendar_month(user, year, month)
        user.has_perm.return_value = False
        with self.assertRaises(PermissionDenied):
            queries.calendar_month(user, 2026, 11)

    @patch.object(queries, "require_active")
    @patch.object(queries.CalendarEvent.objects, "filter")
    @patch.object(queries.MedicationTreatment.objects, "filter")
    @patch.object(queries.DoseAdministration.objects, "filter")
    def test_confirmed_doses_and_overlap_query(
        self, outcomes, treatments, events, active
    ):
        child = Child(pk=1, first_name="Baby")
        treatment = MedicationTreatment(
            pk=1,
            child=child,
            name="Medicine",
            dosage=1,
            dosage_unit="ml",
            instructions="",
            start=NOW,
            interval_minutes=1440,
            time_zone="UTC",
        )
        medication = Medication(
            pk=1,
            child=child,
            name="Snapshot",
            dosage=1,
            dosage_unit="ml",
            time=NOW,
            notes="",
        )
        outcome = SimpleNamespace(
            status="given",
            treatment_id=1,
            scheduled_at=NOW,
            medication=medication,
            treatment=treatment,
            unscheduled=False,
        )
        outcomes.return_value.select_related.return_value = [outcome]
        treatments.return_value.select_related.return_value = [treatment]
        events.return_value.filter.return_value.select_related.return_value.order_by.return_value = (
            []
        )
        events.return_value.select_related.return_value.order_by.return_value = []
        result = queries.upcoming(
            Mock(), 1, NOW, begin=NOW, end=NOW + timedelta(days=1), overlapping=True
        )
        self.assertEqual([d["title"] for d in result["doses"]], ["Snapshot"])
        self.assertFalse(result["doses"][0]["can_confirm"])
        with queries.timezone.override("America/Sao_Paulo"):
            queries.upcoming(Mock(), now=NOW, dose_days=3)
        self.assertEqual(outcomes.call_args.kwargs["scheduled_at__gte"].hour, 0)
        self.assertEqual(outcomes.call_args.kwargs["scheduled_at__lt"].day, 2)

    def test_transport_and_protected_records(self):
        request = RequestFactory().post("/")
        request.user = Mock()
        with patch.object(api, "calendar_month", return_value={"days": []}) as read:
            self.assertEqual(api.calendar_view(request, 2026, 11), {"days": []})
            read.assert_called_once_with(request.user, 2026, 11, None)
        payload = api.ConfirmationInput(
            scheduled_at=NOW,
            expected_signature="v",
            request_key=uuid4(),
            time_mode="now",
        )
        with patch.object(
            api, "confirm_dose", return_value={"medication_id": 1}
        ) as write:
            self.assertEqual(
                api.confirmation_view.__wrapped__(request, 1, payload),
                {"medication_id": 1},
            )
            write.side_effect = service.DoseConflict("Conflict")
            with self.assertRaises(HttpError) as raised:
                api.confirmation_view.__wrapped__(request, 1, payload)
            self.assertEqual(raised.exception.status_code, 409)

        @errors
        def protected():
            raise ProtectedError("linked", [])

        with self.assertRaises(HttpError) as raised:
            protected()
        self.assertEqual(raised.exception.status_code, 422)

    def test_navigation_order(self):
        from dashboard.workspace.catalog import GROUPS

        self.assertEqual(
            [item[0] for item in GROUPS][:3], ["overview", "incidents", "calendar"]
        )
