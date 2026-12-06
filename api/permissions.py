# -*- coding: utf-8 -*-
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import DjangoModelPermissions, SAFE_METHODS

from babybuddy.activity_features import FEATURE_DISABLED_MESSAGE, feature_enabled


class BabyBuddyDjangoModelPermissions(DjangoModelPermissions):
    perms_map = {
        "GET": ["%(app_label)s.view_%(model_name)s"],
        "OPTIONS": ["%(app_label)s.add_%(model_name)s"],
        "HEAD": [],
        "POST": ["%(app_label)s.add_%(model_name)s"],
        # 'PUT': ['%(app_label)s.change_%(model_name)s'],
        "PATCH": ["%(app_label)s.change_%(model_name)s"],
        "DELETE": ["%(app_label)s.delete_%(model_name)s"],
    }

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS or getattr(
            view, "_ignore_model_permissions", False
        ):
            return True
        model = self._queryset(view).model
        if model._meta.app_label == "core" and not feature_enabled(
            request, model._meta.model_name
        ):
            raise PermissionDenied(FEATURE_DISABLED_MESSAGE, code="feature_disabled")
        return True
