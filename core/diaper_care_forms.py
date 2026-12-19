"""Optional cream use preserves unknown values in historical records."""

from django import forms
from django.utils.translation import gettext_lazy as _
from core.widgets import PillRadioSelect


def cream_value(value):
    return str(value).lower() == "true"


class CreamChoiceField(forms.TypedChoiceField):
    def to_python(self, value):
        return super().to_python(self.prepare_value(value))

    def prepare_value(self, value):
        return str(value).lower() if isinstance(value, bool) else value


class DiaperCareFields(forms.Form):
    rash_severity = forms.ChoiceField(
        label=_("Diaper rash"),
        required=False,
        choices=[
            ("", _("Not recorded")),
            ("mild", _("Mild")),
            ("moderate", _("Moderate")),
            ("severe", _("Severe")),
        ],
        widget=PillRadioSelect,
    )

    def clean_rash_severity(self):
        if "rash_severity" not in self.data and self.instance.pk:
            return self.instance.rash_severity
        return self.cleaned_data["rash_severity"]

    rash_cream = CreamChoiceField(
        label=_("Used diaper rash cream?"),
        choices=[("true", _("Yes")), ("false", _("No"))],
        coerce=cream_value,
        empty_value=None,
        required=False,
        initial="false",
        widget=PillRadioSelect,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk and not self.is_bound:
            self.initial.setdefault("rash_cream", "false")
            if self.initial["rash_cream"] is None:
                self.initial["rash_cream"] = "false"

    def clean_rash_cream(self):
        if "rash_cream" not in self.data and self.instance.pk:
            return self.instance.rash_cream
        return self.cleaned_data["rash_cream"]

    reusable = CreamChoiceField(
        label=_("Reusable diaper"),
        choices=[("false", _("No")), ("true", _("Yes"))],
        coerce=cream_value,
        empty_value=False,
        required=False,
        initial="false",
        widget=PillRadioSelect,
    )

    def clean_reusable(self):
        if "reusable" not in self.data and self.instance.pk:
            return self.instance.reusable
        return self.cleaned_data["reusable"]
