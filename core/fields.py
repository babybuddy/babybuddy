# -*- coding: utf-8 -*-
import datetime

from django import forms
from django.core import signing
from django.utils.html import format_html
from django.utils import timezone
from django.utils.translation import gettext as _

HINT_SALT = "core.fields.LocalDateTimeField.hint"


def encode_hint(instant):
    """Sign an aware datetime so a later request can trust it as a hint."""
    return signing.dumps(
        instant.astimezone(datetime.timezone.utc).isoformat(), salt=HINT_SALT
    )


def hint_input_name(form, name):
    """Name of the hidden input that carries the signed hint for a form field."""
    return f"{form.add_initial_prefix(name)}-hint"


def decode_hint(token):
    """Return the aware datetime signed by `encode_hint`, or None if unusable."""
    try:
        instant = datetime.datetime.fromisoformat(signing.loads(token, salt=HINT_SALT))
    except (signing.BadSignature, ValueError, TypeError):
        return None
    return instant if timezone.is_aware(instant) else None


class NapStartMaxTimeField(forms.TimeField):
    def validate(self, value):
        from core.models import Sleep

        if value < Sleep.settings.nap_start_min:
            raise forms.ValidationError(
                _(
                    "Nap start max. value %(max)s must be greater than nap start min. value %(min)s."
                ),
                code="invalid_nap_start_max",
                params={"max": value, "min": Sleep.settings.nap_start_min},
            )


class NapStartMinTimeField(forms.TimeField):
    def validate(self, value):
        from core.models import Sleep

        if value > Sleep.settings.nap_start_max:
            raise forms.ValidationError(
                _(
                    "Nap start min. value %(min)s must be less than nap start max. value %(max)s."
                ),
                code="invalid_nap_start_min",
                params={"min": value, "max": Sleep.settings.nap_start_max},
            )


class LocalDateTimeBoundField(forms.BoundField):
    """
    Render a signed copy of the displayed instant next to the datetime input.

    The visible value has no offset, so a later POST cannot tell which
    occurrence of a repeated hour the user was shown. `CoreModelForm` reads the
    hidden value back as the field's `initial_hint`.
    """

    def __str__(self):
        html = super().__str__()
        instant = self.initial if not self.form.is_bound else self.field.initial_hint
        if not (isinstance(instant, datetime.datetime) and timezone.is_aware(instant)):
            return html
        return format_html(
            '{}<input type="hidden" name="{}" value="{}">',
            html,
            hint_input_name(self.form, self.name),
            encode_hint(instant),
        )

    __html__ = __str__


class LocalDateTimeField(forms.DateTimeField):
    """
    A DateTimeField that accepts local times that are ambiguous or do not exist.

    An ambiguous time (the repeated hour when clocks go back) keeps the
    occurrence of `initial_hint` when that has the same wall time, so an
    unchanged prefilled value keeps its instant. Otherwise it is read as the
    later occurrence, or as the earlier one when the later is in the future.
    A nonexistent time (the skipped hour when clocks go forward) is read with
    the offset in effect before the transition.

    `initial_hint` is set by the form: the instant a signed hidden input says
    was rendered, or else the form's current initial value.
    """

    initial_hint = None

    def get_bound_field(self, form, field_name):
        return LocalDateTimeBoundField(form, self, field_name)

    def to_python(self, value):
        try:
            return super().to_python(value)
        except forms.ValidationError as e:
            if e.code != "ambiguous_timezone":
                raise
            naive = e.params["datetime"]
        tz = timezone.get_current_timezone()
        utc = datetime.timezone.utc
        earlier = naive.replace(tzinfo=tz, fold=0)
        later = naive.replace(tzinfo=tz, fold=1)
        is_nonexistent = (
            earlier.astimezone(utc).astimezone(tz).replace(tzinfo=None) != naive
        )
        if is_nonexistent:
            return earlier.astimezone(utc)
        hint = self.initial_hint
        if isinstance(hint, datetime.datetime) and timezone.is_aware(hint):
            local_hint = hint.astimezone(tz)
            if local_hint.replace(tzinfo=None, microsecond=0) == naive:
                return naive.replace(tzinfo=tz, fold=local_hint.fold).astimezone(utc)
        if later > timezone.now():
            return earlier.astimezone(utc)
        return later.astimezone(utc)
