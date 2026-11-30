"""Convert profile-based feeding input to canonical storage at the form boundary."""

from django import forms
from django.utils.translation import gettext_lazy as _
from core.breast_side import BREAST_METHODS
from core.feeding_quantities import (
    CANONICAL,
    LABELS,
    FACTORS,
    METHODS,
    convert,
    preferred_unit,
)


class FeedingQuantityFields:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        volume = preferred_unit(self.user, "volume")
        weight = preferred_unit(self.user, "weight")
        units = (["ml", "l"] if volume != "fl_oz" else ["fl_oz"]) + (
            ["g", "kg"] if weight != "oz" else ["oz"]
        )
        if "method" not in self.fields and "type" in self.fields:
            self.fields["type"].choices = [
                (key, label)
                for key, label in self.fields["type"].choices
                if key in ("formula", "fortified breast milk")
            ]
        kind = self.instance.amount_kind
        unit = preferred_unit(self.user, kind or "volume")
        choices = [(key, LABELS[key]) for key in units]
        if self.instance.pk and not kind:
            choices.insert(0, ("", _("Unit not specified")))
            unit = ""
        self.fields["amount_unit"] = forms.ChoiceField(
            label=_("Unit"), choices=choices, required=False, initial=unit
        )
        self.fields["amount_kind"].widget = forms.HiddenInput(
            attrs={"data-workspace-hidden": True}
        )
        self.initial["amount_unit"] = unit
        if not self.is_bound and kind and self.instance.amount is not None:
            self.initial["amount"] = convert(
                self.instance.amount, kind, CANONICAL[kind], unit
            )

    def clean(self):
        data = super().clean()
        allowed = METHODS.get(data.get("type"))
        if allowed and "method" in self.fields and data.get("method") not in allowed:
            self.add_error(
                "method", _("Choose a method that matches the feeding type.")
            )
        if data.get("method", self.instance.method) in BREAST_METHODS:
            data["amount"], data["amount_kind"], data["amount_unit"] = None, "", ""
            for name in ("amount", "amount_kind", "amount_unit"):
                self.errors.pop(name, None)
            return data
        unit, amount = data.get("amount_unit"), data.get("amount")
        if "amount_unit" not in self.data:
            return data
        kind = next((kind for kind, units in FACTORS.items() if unit in units), "")
        data["amount_kind"] = kind
        if kind == "weight" and data.get(
            "type", getattr(self.instance, "type", "")
        ) in ("formula", "fortified breast milk"):
            self.add_error(
                "amount_unit", _("Choose a volume unit for this feeding type.")
            )
            return data
        if amount is not None and not kind and not self.instance.pk:
            self.add_error("amount_unit", _("Choose a measurement unit."))
        if amount is not None and kind:
            try:
                data["amount"] = convert(amount, kind, unit, CANONICAL[kind])
            except ValueError:
                self.add_error("amount", _("Enter a valid measurement."))
        return data
