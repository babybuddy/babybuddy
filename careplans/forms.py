"""Shared appointment form contract for the Nuxt workspace."""

from datetime import time
from decimal import Decimal
from zoneinfo import ZoneInfoNotFoundError
from core.medications.domain.schedule import Schedule
from core.medications.domain.treatment_mode import validate_mode
from zoneinfo import ZoneInfo
from django import forms
from django.utils import timezone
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
    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.initial.get("cancelled") and not instance.cancelled:
            instance.alerts_started_at = timezone.now()
        if commit:
            instance.save()
            self.save_m2m()
        return instance

    interval_value = forms.DecimalField(
        label=_("Interval"),
        required=False,
        min_value=Decimal("0.0001"),
        max_digits=14,
        decimal_places=4,
        help_text=_("Choose an interval OR daily times, not both."),
    )
    interval_unit = forms.ChoiceField(
        label=_("Interval unit"),
        required=False,
        initial="hours",
        choices=[("minutes", _("Minutes")), ("hours", _("Hours"))],
        widget=forms.RadioSelect,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound and "schedule_mode" not in self.data:
            self.data = self.data.copy()
            self.data["schedule_mode"] = self.instance.schedule_mode
        if (
            self.data.get("schedule_mode")
            if self.is_bound
            else self.initial.get("schedule_mode")
        ) == "manual":
            self.fields["start"].required = False
        minutes = self.initial.get("interval_minutes")
        if minutes:
            whole_hours = minutes % 60 == 0
            self.initial["interval_value"] = minutes // 60 if whole_hours else minutes
            self.initial["interval_unit"] = "hours" if whole_hours else "minutes"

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
            "schedule_mode",
            "start",
            "end",
            "interval_minutes",
            "interval_value",
            "interval_unit",
            "daily_times",
            "time_zone",
            "cancelled",
        ]
        widgets = {
            "child": ChildRadioSelect,
            "start": DateTimeInput,
            "end": DateTimeInput,
            "dosage_unit": forms.RadioSelect,
            "schedule_mode": forms.RadioSelect,
            "interval_minutes": forms.HiddenInput,
        }

    def clean(self):
        values = super().clean()
        if values.get("schedule_mode") == "manual" and not values.get("start"):
            values["start"] = timezone.now()
        if "interval_value" in self.data or "interval_unit" in self.data:
            amount = values.get("interval_value")
            unit = values.get("interval_unit")
            values["interval_minutes"] = None
            if amount is not None:
                if unit not in ("minutes", "hours"):
                    self.add_error("interval_unit", _("Choose minutes or hours."))
                else:
                    minutes = amount * (60 if unit == "hours" else 1)
                    if (
                        minutes != minutes.to_integral_value()
                        or not 1 <= minutes <= 2147483647
                    ):
                        self.add_error(
                            "interval_value",
                            _(
                                "Enter an interval equivalent to a positive whole number of minutes."
                            ),
                        )
                    else:
                        values["interval_minutes"] = int(minutes)
        if values.get("dosage") is not None and values["dosage"] <= 0:
            self.add_error("dosage", _("Enter a positive dose."))
        if all(values.get(key) for key in ("start", "time_zone")):
            try:
                mode = values.get("schedule_mode", "scheduled")
                validate_mode(
                    mode, values.get("interval_minutes"), values.get("daily_times", "")
                )
                if mode == "manual":
                    ZoneInfo(values["time_zone"])
                    if values.get("end") and values["end"] <= values["start"]:
                        raise ValueError
                else:
                    treatment_schedule(values)
            except (ValueError, ZoneInfoNotFoundError):
                self.add_error(
                    None,
                    _("Check the interval or daily times, time zone and end date."),
                )
        return values
