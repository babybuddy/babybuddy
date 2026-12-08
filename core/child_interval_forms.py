"""Profile choices for time-based or daily-target diaper intervals."""

from django import forms
from django.utils.translation import gettext_lazy as _
from core.widgets import PillRadioSelect


class ChildIntervalFields(forms.Form):
    diaper_interval_mode = forms.ChoiceField(
        label=_("Diaper change color indicator"),
        required=False,
        choices=[
            ("off", _("Disabled")),
            ("interval", _("Time interval")),
            ("target", _("Daily target")),
        ],
        widget=PillRadioSelect(),
        help_text=_(
            "Choose a time interval or a daily target. Colors follow the elapsed time since the last change."
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in (
            "feeding_interval_minutes",
            "diaper_interval_minutes",
            "diaper_daily_target",
        ):
            self.fields[name].min_value = 1
            self.fields[name].widget.attrs["min"] = 1
        self.initial["diaper_interval_mode"] = (
            "target"
            if self.instance.diaper_daily_target
            else "interval" if self.instance.diaper_interval_minutes else "off"
        )

    def clean(self):
        data = super().clean()
        mode = data.get("diaper_interval_mode")
        if mode == "off":
            data["diaper_interval_minutes"] = data["diaper_daily_target"] = None
        elif mode in ("interval", "target"):
            chosen, other = (
                ("diaper_interval_minutes", "diaper_daily_target")
                if mode == "interval"
                else ("diaper_daily_target", "diaper_interval_minutes")
            )
            data[other] = None
            if data.get(chosen) is None and chosen not in self.errors:
                self.add_error(chosen, _("This field is required."))
        elif data.get("diaper_interval_minutes") and data.get("diaper_daily_target"):
            self.add_error(
                "diaper_daily_target",
                _("Choose either a time interval or a daily target."),
            )
        return data
