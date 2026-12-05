"""User-specific measurement display; unknown legacy units remain explicit."""

from django.utils import formats
from django.utils.translation import gettext as _
from .measurement_units import convert, LABELS
from .measurement_forms import preferred_unit

QUANTITIES = {
    "weight": "weight",
    "height": "length",
    "head_circumference": "length",
    "temperature": "temperature",
}


def display_value(instance, field, user=None):
    value = getattr(instance, field)
    source = getattr(instance, "unit", "")
    if not source:
        return formats.number_format(value) + " · " + _("Unit not specified")
    quantity = QUANTITIES[field]
    target = preferred_unit(user, quantity)
    value = convert(value, source, target, quantity)
    return formats.number_format(round(value, 2)) + " " + LABELS[target]
