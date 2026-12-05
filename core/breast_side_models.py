"""Django model boundary for shared breast-side invariants."""

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _, gettext_noop
from core.breast_side import BREAST_METHODS, SideError, last_breast, pumping_total


def normalize(instance):
    try:
        if instance.model_name == "feeding":
            instance.last_breast = last_breast(instance.method, instance.last_breast)
            if instance.method in BREAST_METHODS:
                instance.amount = None
                instance.amount_kind = ""
            elif instance.amount_kind == "weight" and instance.type in (
                "formula",
                "fortified breast milk",
            ):
                raise ValidationError(
                    {"amount_kind": _("Choose a volume unit for this feeding type.")}
                )
        else:
            instance.amount = pumping_total(
                instance.amount, instance.left_amount, instance.right_amount
            )
    except SideError as error:
        raise ValidationError({error.field: _(str(error))}) from error


class BreastSideMixin:
    def save(self, *args, **kwargs):
        fields = (
            {"method", "last_breast", "amount", "amount_kind"}
            if self.model_name == "feeding"
            else {"amount", "left_amount", "right_amount"}
        )
        selected = kwargs.get("update_fields")
        if selected is None or fields.intersection(selected):
            normalize(self)
            if selected is not None:
                kwargs["update_fields"] = set(selected) | fields
        return super().save(*args, **kwargs)


# Mark domain messages for extraction without introducing Django into the rules.
DOMAIN_MESSAGES = (
    gettext_noop("Choose left or right breast."),
    gettext_noop("The last breast must match the feeding method."),
    gettext_noop("The last breast only applies to breastfeeding."),
    gettext_noop("Enter both breast amounts, using zero when needed."),
    gettext_noop("Enter a finite, non-negative amount."),
    gettext_noop("The combined amount must be positive and finite."),
)
