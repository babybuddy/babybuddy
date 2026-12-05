"""Protect linked care records from legacy clients without expression fields."""

from django.utils.translation import gettext as _
from rest_framework.exceptions import ValidationError


def protect_linked_update(instance, attrs):
    if instance is None or not instance.pk:
        return False
    linked = (
        bool(instance.feeding_id)
        if instance.model_name == "pumping"
        else getattr(instance, "milk_expression", None) is not None
    )
    if linked and any(
        name in attrs and attrs[name] != getattr(instance, name)
        for name in ("child", "start", "end", "type", "method", "amount")
    ):
        raise ValidationError(
            _("Edit associated milk expression through the breastfeeding record.")
        )
    return linked
