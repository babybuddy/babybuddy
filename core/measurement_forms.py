"""Translate a user's input/display units at the Django form boundary."""

from django import forms
from django.utils.translation import gettext_lazy as _
from .measurement_units import convert, CANONICAL, DEFAULTS, LABELS, UNITS


def preferred_unit(user, quantity):
    settings = getattr(user, "settings", None)
    value = getattr(settings, f"{quantity}_unit", DEFAULTS[quantity])
    return value if value in UNITS[quantity] else DEFAULTS[quantity]


class MeasurementInput(forms.NumberInput):
    template_name = "core/measurement_input.html"

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context["widget"]["unit_label"] = self.attrs["data-unit-label"]
        context["widget"]["unit_id"] = f"unit-{name}"
        description = context["widget"]["attrs"].get("aria-describedby", "")
        context["widget"]["attrs"][
            "aria-describedby"
        ] = f"{description} unit-{name}".strip()
        return context


class MeasurementFields:
    measurement_field = ""
    quantity = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        unit = preferred_unit(self.user, self.quantity)
        self.fields["unit"] = forms.ChoiceField(
            label=_("Unit"),
            choices=[(key, LABELS[key]) for key in UNITS[self.quantity]],
            initial=unit,
            widget=forms.HiddenInput(attrs={"data-workspace-hidden": True}),
        )
        self.initial["unit"] = unit
        input_unit = (
            self.data.get("unit", DEFAULTS[self.quantity]) if self.is_bound else unit
        )
        if input_unit not in UNITS[self.quantity]:
            input_unit = unit
        self.fields[self.measurement_field].widget = MeasurementInput(
            attrs={
                **self.fields[self.measurement_field].widget.attrs,
                "data-unit-label": LABELS[input_unit],
            }
        )
        if not self.is_bound and self.instance.pk:
            self.initial[self.measurement_field] = convert(
                getattr(self.instance, self.measurement_field),
                self.instance.unit or DEFAULTS[self.quantity],
                unit,
                self.quantity,
            )

    def clean(self):
        data = super().clean()
        value, unit = data.get(self.measurement_field), data.get("unit")
        # Classic integrations without a unit keep their historic metric/Celsius input.
        if not unit and "unit" not in self.data:
            self.errors.pop("unit", None)
            unit = DEFAULTS[self.quantity]
        if value is not None and unit:
            try:
                canonical = convert(
                    value, unit, CANONICAL[self.quantity], self.quantity
                )
                if canonical < 0 or (self.quantity != "temperature" and canonical == 0):
                    raise ValueError
                data[self.measurement_field] = canonical
                self.instance.unit = CANONICAL[self.quantity]
                data["unit"] = CANONICAL[self.quantity]
            except (ValueError, KeyError):
                self.add_error(self.measurement_field, _("Enter a valid measurement."))
        return data
