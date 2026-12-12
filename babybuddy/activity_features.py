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


FEATURE_DISABLED_MESSAGE = _("This feature is disabled in Site Settings.")


def disabled_features(request):
    from babybuddy.models import SiteFeatures

    if not hasattr(request, "_site_disabled_features"):
        selection = (
            SiteFeatures.objects.filter(pk=1)
            .values_list("disabled_features", flat=True)
            .first()
        )
        request._site_disabled_features = frozenset(selection or ())
    return request._site_disabled_features


def feature_enabled(request, feature):
    return feature not in Feature.values or feature not in disabled_features(request)


def feature_permission_available(request, permission):
    app, _, codename = permission.partition(".")
    action, _, feature = codename.partition("_")
    if app == "core" and action in ("add", "change", "delete"):
        return feature_enabled(request, feature)
    return True
