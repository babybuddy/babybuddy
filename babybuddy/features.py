from django.core.exceptions import ValidationError
from django.db.models import TextChoices
from django.utils.translation import gettext_lazy as _


class Feature(TextChoices):
    """Stable identifiers for activity and measurement types."""

    BMI = "bmi", _("BMI")
    DIAPER_CHANGE = "diaperchange", _("Diaper Changes")
    FEEDING = "feeding", _("Feeding")
    HEAD_CIRCUMFERENCE = "headcircumference", _("Head Circumference")
    HEIGHT = "height", _("Height")
    MEDICATION = "medication", _("Medication")
    NOTE = "note", _("Notes")
    PUMPING = "pumping", _("Pumping")
    SLEEP = "sleep", _("Sleep")
    TEMPERATURE = "temperature", _("Temperature")
    TIMER = "timer", _("Timers")
    TUMMY_TIME = "tummytime", _("Tummy Time")
    WEIGHT = "weight", _("Weight")


def validate_hidden_features(value):
    if not isinstance(value, list) or any(
        not isinstance(feature, str) or feature not in Feature.values
        for feature in value
    ):
        raise ValidationError(_("Select valid features."), code="invalid_feature")


def hidden_features_for(user):
    settings = getattr(user, "settings", None)
    return getattr(settings, "hidden_features", ())


def can_show_feature(user, feature, action="view"):
    return feature not in hidden_features_for(user) and user.has_perm(
        f"core.{action}_{feature}"
    )
