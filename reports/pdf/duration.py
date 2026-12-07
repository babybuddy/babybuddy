"""Readable localized durations for printed reports."""

from django.utils.formats import number_format
from django.utils.translation import gettext as _


def duration_label(seconds):
    hours, remainder = divmod(max(0, int(seconds + 0.5)), 3600)
    minutes, seconds = divmod(remainder, 60)
    parts = []
    if hours:
        parts.append(_("%(hours)s h") % {"hours": number_format(hours)})
    if minutes:
        parts.append(_("%(minutes)s min") % {"minutes": number_format(minutes)})
    if seconds or not parts:
        parts.append(_("%(seconds)s s") % {"seconds": number_format(seconds)})
    return " ".join(parts)
