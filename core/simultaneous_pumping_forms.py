"""Optional expression fields shared by the classic and Ninja feeding forms."""

from django import forms
from django.core.exceptions import PermissionDenied
from django.utils.translation import gettext_lazy as _, gettext_noop
from core.widgets import PillRadioSelect
from core.simultaneous_pumping import expression_side, validate_expression
from core.simultaneous_pumping_service import persist_expression, require_permission

FIELDS = ("simultaneous_pumping", "pumping_side", "pumping_method", "pumping_amount_ml")


class SimultaneousPumpingFields(forms.Form):
    simultaneous_pumping = forms.BooleanField(
        label=_("Milk expression on the other breast"), required=False
    )
    pumping_side = forms.ChoiceField(
        label=_("Expression breast"),
        required=False,
        widget=PillRadioSelect(),
        choices=[
            ("", _("Choose")),
            ("left", _("Left breast")),
            ("right", _("Right breast")),
        ],
    )
    pumping_method = forms.ChoiceField(
        label=_("Expression method"),
        required=False,
        widget=PillRadioSelect(),
        choices=[
            ("", _("Choose")),
            ("active", _("Active expression")),
            ("passive", _("Passive expression")),
        ],
    )
    pumping_amount_ml = forms.FloatField(
        label=_("Expressed milk (mL)"),
        required=False,
        help_text=_(
            "Recorded separately from milk intake, without an inferred duration."
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from core.models import Pumping

        self.expression = (
            Pumping.objects.filter(feeding_id=self.instance.pk).first()
            if self.instance.pk
            else None
        )
        self.expression_writable = bool(
            self.user
            and self.user.has_perms(
                (
                    "core.view_pumping",
                    "core.change_pumping" if self.expression else "core.add_pumping",
                )
            )
        )
        if self.user and self.user.has_perm("core.view_pumping") and self.expression:
            row = self.expression
            self.initial.update(
                simultaneous_pumping=True,
                pumping_side=expression_side(row.left_amount, row.right_amount),
                pumping_method=row.expression_method,
                pumping_amount_ml=row.amount,
            )
        for name in FIELDS:
            self.fields[name].disabled = not self.expression_writable

    def clean(self):
        data = super().clean()
        self.write_expression = "simultaneous_pumping" in self.data
        if not self.expression_writable:
            if self.write_expression and self.data.get("simultaneous_pumping") not in (
                False,
                None,
                "",
                "false",
                "False",
                "0",
                0,
            ):
                raise PermissionDenied
            self.write_expression = False
        enabled = (
            data.get("simultaneous_pumping")
            if self.write_expression
            else bool(self.expression)
        )
        if self.write_expression and (enabled or self.expression):
            require_permission(self.user, self.expression is not None, enabled)
        if enabled:
            row = self.expression
            side, method, amount = (
                (
                    data.get("pumping_side"),
                    data.get("pumping_method"),
                    data.get("pumping_amount_ml"),
                )
                if self.write_expression
                else (
                    expression_side(row.left_amount, row.right_amount),
                    row.expression_method,
                    row.amount,
                )
            )
            try:
                validate_expression(
                    data.get("type"), data.get("method"), side, method, amount
                )
                if (
                    row
                    and not self.write_expression
                    and getattr(data.get("child"), "pk", None) != row.child_id
                ):
                    raise ValueError("Milk expression must belong to the same child.")
            except ValueError as error:
                raise forms.ValidationError(_(str(error))) from error
        elif self.write_expression:
            for name in FIELDS[1:]:
                self.errors.pop(name, None)
        return data

    def _save_m2m(self):
        super()._save_m2m()
        if self.write_expression:
            persist_expression(
                self.instance,
                self.user,
                self.cleaned_data.get("simultaneous_pumping", False),
                self.cleaned_data.get("pumping_side"),
                self.cleaned_data.get("pumping_method"),
                self.cleaned_data.get("pumping_amount_ml"),
            )


DOMAIN_MESSAGES = (
    gettext_noop("Milk expression requires breastfeeding."),
    gettext_noop("Choose the breast used for milk expression."),
    gettext_noop("Choose the other breast for milk expression."),
    gettext_noop("Choose active or passive milk expression."),
    gettext_noop("Enter a positive milk expression amount in mL."),
)
