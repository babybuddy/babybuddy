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
    def test_models_names(self):
        self.assertEqual(str(CalendarEvent(title="Visit")), "Visit")
        self.assertEqual(str(MedicationTreatment(name="Medicine")), "Medicine")

    def test_form_rules(self):
        for end in [None, NOW, NOW + timedelta(hours=1)]:
            with patch.object(
                forms.ModelForm, "clean", return_value={"start": NOW, "end": end}
            ), patch.object(CalendarEventForm, "add_error") as error:
                CalendarEventForm().clean()
                self.assertEqual(error.called, end == NOW)
        for values, invalid in [
            ({}, False),
            ({"dosage": Decimal("-1")}, True),
            ({"start": NOW, "time_zone": "invalid"}, True),
            ({"start": NOW, "time_zone": "UTC", "interval_minutes": 60}, False),
        ]:
            with patch.object(
                forms.ModelForm, "clean", return_value=values
            ), patch.object(MedicationTreatmentForm, "add_error") as error:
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
        self.assertEqual(len(result["doses"]), 3)
        self.assertEqual(result["doses"][0]["detail"], "2 ML · Registered instructions")
        self.assertEqual(result["until"], (NOW + timedelta(days=3)).isoformat())
        events.assert_called_once_with(
            cancelled=False,
            start__gte=NOW,
            start__lt=NOW + timedelta(days=3),
            child_id=1,
        )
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
        service.assert_called_once_with(request.user, 1)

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
