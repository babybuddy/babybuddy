from django.contrib.auth.context_processors import PermLookupDict, PermWrapper
from django.utils.functional import SimpleLazyObject

from babybuddy.activity_features import Feature, disabled_features, feature_enabled

MEASUREMENT_MENU_FEATURES = (
    Feature.BMI,
    Feature.HEAD_CIRCUMFERENCE,
    Feature.HEIGHT,
    Feature.TEMPERATURE,
    Feature.WEIGHT,
)
ACTIVITY_MENU_FEATURES = (
    Feature.DIAPER_CHANGE,
    Feature.FEEDING,
    Feature.MEDICATION,
    Feature.PUMPING,
    Feature.SLEEP,
    Feature.TUMMY_TIME,
)


class ActivityPermLookup(PermLookupDict):
    def __init__(self, request, user, app_label):
        super().__init__(user, app_label)
        self.request = request

    def __getitem__(self, codename):
        # This proxy controls presentation. Views and API endpoints still apply
        # the user's ordinary read permissions to the stored records.
        _, _, feature = codename.partition("_")
        return super().__getitem__(codename) and feature_enabled(self.request, feature)


class ActivityPermWrapper(PermWrapper):
    def __init__(self, request, user):
        super().__init__(user)
        self.request = request

    def __getitem__(self, app_label):
        if app_label == "core":
            return ActivityPermLookup(self.request, self.user, app_label)
        return super().__getitem__(app_label)


def activity_permissions(request):
    if not hasattr(request, "user"):
        return {}
    perms = ActivityPermWrapper(request, request.user)
    return {
        "perms": perms,
        "activity_menus": SimpleLazyObject(lambda: activity_menus(perms["core"])),
        "site_disabled_features": SimpleLazyObject(lambda: disabled_features(request)),
    }


def activity_menus(core_perms):
    return {
        "measurements": any(
            core_perms[f"view_{feature}"] or core_perms[f"add_{feature}"]
            for feature in MEASUREMENT_MENU_FEATURES
        ),
        "activities": any(
            core_perms[f"view_{feature}"] or core_perms[f"add_{feature}"]
            for feature in ACTIVITY_MENU_FEATURES
        ),
        "quick_add": any(
            core_perms[f"add_{feature}"]
            for feature in (*ACTIVITY_MENU_FEATURES, Feature.NOTE)
        ),
    }
