"""Shared appointment form contract for the Nuxt workspace."""

from datetime import time
from zoneinfo import ZoneInfoNotFoundError
from core.medications.domain.schedule import Schedule
from django import forms
from django.utils.translation import gettext_lazy as _
from babybuddy.widgets import DateTimeInput
from core.widgets import ChildRadioSelect
from .models import CalendarEvent, MedicationTreatment


class CalendarEventForm(forms.ModelForm):
    class Meta:
        model = CalendarEvent
        fields = ["child", "title", "start", "end", "location", "notes", "cancelled"]
        widgets = {
            "child": ChildRadioSelect,
            "start": DateTimeInput,
            "end": DateTimeInput,
        }

    def clean(self):
        values = super().clean()
        if (
            values.get("start")
            and values.get("end")
            and values["end"] <= values["start"]
        ):
            self.add_error("end", _("End must follow start."))
        return values


def treatment_schedule(values):
    return Schedule(
        values["start"],
        values["time_zone"],
        values.get("end"),
        values.get("interval_minutes"),
        tuple(
            time.fromisoformat(item.strip())
            for item in values.get("daily_times", "").split(",")
            if item.strip()
        ),
    )


class MedicationTreatmentForm(forms.ModelForm):
    class Meta:
        model = MedicationTreatment
        labels = {"dosage": _("Dose amount")}
        help_texts = {
            "interval_minutes": _("Choose an interval OR daily times, not both."),
            "end": _("Leave empty for an ongoing treatment."),
        }
        fields = [
            "child",
            "name",
            "dosage",
            "dosage_unit",
            "instructions",
            "start",
            "end",
            "interval_minutes",
            "daily_times",
            "time_zone",
            "cancelled",
        ]
        widgets = {
            "child": ChildRadioSelect,
            "start": DateTimeInput,
            "end": DateTimeInput,
            "dosage_unit": forms.RadioSelect,
        }

    def clean(self):
        values = super().clean()
        if values.get("dosage") is not None and values["dosage"] <= 0:
            self.add_error("dosage", _("Enter a positive dose."))
        if all(values.get(key) for key in ("start", "time_zone")):
            try:
                treatment_schedule(values)
            except (ValueError, ZoneInfoNotFoundError):
                self.add_error(
                    None,
                    _("Check the interval or daily times, time zone and end date."),
                )
        return values
