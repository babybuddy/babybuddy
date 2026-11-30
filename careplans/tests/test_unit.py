from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch, Mock
from django.test import SimpleTestCase, RequestFactory
from django import forms
from django.core.exceptions import PermissionDenied
from careplans.models import CalendarEvent, MedicationTreatment
from careplans.forms import CalendarEventForm, MedicationTreatmentForm
from careplans import queries
from api_v2.upcoming import upcoming_view

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


class UpcomingTests(SimpleTestCase):
    def setUp(self):
        patcher = patch.object(queries.DoseAdministration.objects, "filter")
        self.confirmed = patcher.start()
        self.confirmed.return_value.select_related.return_value = []
        self.addCleanup(patcher.stop)

    def test_models_names(self):
        self.assertEqual(str(CalendarEvent(title="Visit")), "Visit")
        self.assertEqual(str(MedicationTreatment(name="Medicine")), "Medicine")

    def test_form_rules(self):
        for end in [None, NOW, NOW + timedelta(hours=1)]:
            with (
                patch.object(
                    forms.ModelForm, "clean", return_value={"start": NOW, "end": end}
                ),
                patch.object(CalendarEventForm, "add_error") as error,
            ):
                CalendarEventForm().clean()
                self.assertEqual(error.called, end == NOW)
        for values, invalid in [
            ({}, False),
            ({"dosage": Decimal("-1")}, True),
            ({"start": NOW, "time_zone": "invalid"}, True),
            ({"start": NOW, "time_zone": "UTC", "interval_minutes": 60}, False),
        ]:
            with (
                patch.object(forms.ModelForm, "clean", return_value=values),
                patch.object(MedicationTreatmentForm, "add_error") as error,
            ):
                MedicationTreatmentForm().clean()
                self.assertEqual(error.called, invalid)

    @patch.object(queries, "require_active")
    @patch.object(CalendarEvent.objects, "filter")
    @patch.object(MedicationTreatment.objects, "filter")
    def test_future_window_and_children(self, treatments, events, active):
        user = Mock()
        user.has_perm.return_value = True
        events.return_value.select_related.return_value.order_by.return_value = [
            CalendarEvent(pk=2, title="Visit", start=NOW, location="Clinic", child_id=1)
        ]
        event = events.return_value.select_related.return_value.order_by.return_value[0]
        from core.models import Child

        event.child = Child(pk=1, first_name="Baby")
        treatment = MedicationTreatment(
            pk=3,
            name="Medicine",
            dosage=Decimal("2"),
            dosage_unit="ml",
            start=NOW,
            end=NOW + timedelta(days=4),
            interval_minutes=1440,
            time_zone="UTC",
            instructions="Registered instructions",
            child=event.child,
        )
        treatments.return_value.select_related.return_value = [treatment]
        result = queries.upcoming(user, 1, NOW)
        self.assertEqual(len(result["events"]), 1)
        self.assertEqual(len(result["doses"]), 1)
        self.assertEqual(result["doses"][0]["detail"], "2 ML · Registered instructions")
        self.assertEqual(result["until"], (NOW + timedelta(days=3)).isoformat())
        events.assert_called_once_with(
            cancelled=False,
            start__gte=NOW,
            start__lt=NOW + timedelta(days=3),
            child_id=1,
        )
        treatment.instructions = ""
        self.assertEqual(queries.upcoming(user, 1, NOW)["doses"][0]["detail"], "2 ML")
        user.has_perm.side_effect = lambda permission: permission == "core.view_child"
        with patch.object(queries.timezone, "now", return_value=NOW):
            self.assertEqual(queries.upcoming(user)["events"], [])
        user.has_perm.side_effect = None
        user.has_perm.return_value = False
        with self.assertRaises(PermissionDenied):
            queries.upcoming(user, now=NOW)

    @patch("api_v2.upcoming.upcoming", return_value={"events": []})
    def test_router_delegates(self, service):
        request = RequestFactory().get("/")
        request.user = Mock()
        self.assertEqual(upcoming_view(request, 1), {"events": []})
        service.assert_called_once_with(request.user, 1, dose_days=1)

    @patch.object(queries, "require_active")
    @patch.object(MedicationTreatment.objects, "filter")
    def test_invalid_schedule_reports_validation_error(self, treatments, active):
        from django.core.exceptions import ValidationError
        from core.models import Child

        user = Mock()
        user.has_perm.side_effect = lambda name: name != "careplans.view_calendarevent"
        treatments.return_value.select_related.return_value = [
            MedicationTreatment(
                child=Child(), start=NOW, interval_minutes=0, time_zone="UTC"
            )
        ]
        with self.assertRaises(ValidationError):
            queries.upcoming(user, now=NOW)

    def test_child_permission_is_required_for_calendar_resources(self):
        from dashboard.workspace.catalog import RESOURCES, allowed

        user = Mock()
        user.has_perm.side_effect = lambda name: name != "core.view_child"
        for resource in RESOURCES:
            if resource.kind in ("events", "treatments"):
                for action in ("view", "add", "change", "delete"):
                    self.assertFalse(allowed(user, resource, action))

    def test_interval_unit_conversion_and_legacy_contract(self):
        scenarios = [
            ("8", "hours", 480, None),
            ("30", "minutes", 30, None),
            ("1.5", "hours", 90, None),
            ("0.5", "minutes", None, "interval_value"),
            ("0", "hours", None, "interval_value"),
            ("-1", "minutes", None, "interval_value"),
            ("999999999", "hours", None, "interval_value"),
            ("1", "", None, "interval_unit"),
            ("1", "days", None, "interval_unit"),
            (None, "hours", None, None),
        ]
        for amount, unit, expected, field in scenarios:
            with self.subTest(amount=amount, unit=unit):
                values = {
                    "interval_value": Decimal(amount) if amount is not None else None,
                    "interval_unit": unit,
                }
                form = MedicationTreatmentForm(
                    data={"interval_value": amount or "", "interval_unit": unit}
                )
                with (
                    patch.object(forms.ModelForm, "clean", return_value=values),
                    patch.object(form, "add_error") as error,
                ):
                    self.assertEqual(form.clean()["interval_minutes"], expected)
                    if field:
                        self.assertEqual(error.call_args.args[0], field)
                    else:
                        error.assert_not_called()
        values = {"interval_minutes": 45}
        with patch.object(forms.ModelForm, "clean", return_value=values):
            self.assertEqual(
                MedicationTreatmentForm(data=values).clean()["interval_minutes"], 45
            )

    def test_interval_initial_values_and_translated_projection(self):
        from dashboard.workspace.form_projection import project_form
        from django.utils.translation import override

        for minutes, amount, unit in [
            (480, 8, "hours"),
            (90, 90, "minutes"),
            (None, "", "hours"),
        ]:
            form = MedicationTreatmentForm(
                instance=MedicationTreatment(interval_minutes=minutes)
            )
            self.assertEqual(form["interval_value"].value() or "", amount)
            self.assertEqual(form["interval_unit"].value(), unit)
        form.fields.pop("child")
        with override("pt-br"):
            fields = {field["name"]: field for field in project_form(form)}
        self.assertNotIn("interval_minutes", fields)
        self.assertEqual(fields["interval_value"]["label"], "Intervalo")
        self.assertEqual(fields["interval_unit"]["type"], "radio")
        self.assertEqual(
            fields["interval_unit"]["options"],
            [
                {"value": "minutes", "label": "Minutos"},
                {"value": "hours", "label": "Horas"},
            ],
        )

    def test_instructions_are_optional_in_model_and_form(self):
        field = MedicationTreatment._meta.get_field("instructions")
        self.assertTrue(field.blank)
        self.assertEqual(field.clean("", MedicationTreatment()), "")
        form = MedicationTreatmentForm()
        self.assertFalse(form.fields["instructions"].required)
        self.assertEqual(form.fields["instructions"].clean(""), "")
