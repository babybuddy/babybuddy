from django.contrib.auth.context_processors import PermLookupDict, PermWrapper
from django.utils.functional import SimpleLazyObject

from babybuddy.activity_features import disabled_features, feature_permission_available


class ActivityPermLookup(PermLookupDict):
    def __init__(self, request, user, app_label):
        super().__init__(user, app_label)
        self.request = request

    def __getitem__(self, codename):
        return super().__getitem__(codename) and feature_permission_available(
            self.request, f"{self.app_label}.{codename}"
        )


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
    return {
        "perms": ActivityPermWrapper(request, request.user),
        "site_disabled_features": SimpleLazyObject(lambda: disabled_features(request)),
    }
