"""Shared form behavior for total-only and detailed pumping records."""

from django import forms
from django.utils.translation import gettext_lazy as _
from core.breast_side import last_breast, pumping_total, SideError
from core.widgets import PillRadioSelect


class PumpingFields(forms.Form):
    amount = forms.FloatField(label=_("Amount"), required=False)
    amount_mode = forms.ChoiceField(
        label=_("Amount recording"),
        required=False,
        initial="total",
        choices=[("total", _("Total only")), ("sides", _("By breast"))],
        widget=PillRadioSelect(),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if (
            self.instance.left_amount is not None
            or self.instance.right_amount is not None
        ):
            self.initial["amount_mode"] = "sides"

    def clean(self):
        data = super().clean()
        mode = data.get("amount_mode")
        if mode == "total":
            data["left_amount"] = data["right_amount"] = None
        detailed = mode == "sides" or any(
            data.get(name) is not None for name in ("left_amount", "right_amount")
        )
        if detailed:
            left, right = data.get("left_amount"), data.get("right_amount")
            if left is None and right is None:
                self.add_error(
                    "left_amount",
                    _("Enter both breast amounts, using zero when needed."),
                )
            else:
                try:
                    data["amount"] = pumping_total(data.get("amount"), left, right)
                except SideError:
                    # Model.clean reports cross-field errors once, after binding.
                    pass
        elif data.get("amount") is None:
            self.add_error("amount", _("This field is required."))
        return data


class PumpingAdminForm(PumpingFields, forms.ModelForm):
    class Meta:
        from core.models import Pumping

        model = Pumping
        fields = "__all__"


class FeedingFields(forms.Form):
    last_breast = forms.ChoiceField(
        label=_("Last breast"),
        required=False,
        choices=[
            ("", _("Unknown")),
            ("left", _("Left breast")),
            ("right", _("Right breast")),
        ],
        widget=PillRadioSelect(),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["last_breast"] = last_breast(
                self.instance.method, self.instance.last_breast
            )
