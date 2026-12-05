"""Localized feeding quantities without inferring legacy units."""

from django.utils import formats
from django.utils.translation import gettext as _
from core.feeding_quantities import CANONICAL, LABELS, convert, preferred_unit


def amount_display(row, user=None):
    kind = row.amount_kind
    if not kind:
        return f'{formats.number_format(row.amount)} {_("Unit not specified")}'
    unit = preferred_unit(user, kind)
    value = convert(row.amount, kind, CANONICAL[kind], unit)
    return f"{formats.number_format(round(value, 6))} {LABELS[unit]}"
