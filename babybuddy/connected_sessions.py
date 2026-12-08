"""Revocable app sessions established from independent connected credentials."""

from django.contrib.auth import login, logout
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.utils.translation import gettext as _

from . import connected_apps
from .connected_app_models import ConnectedApp

SESSION_KEY = "connected_app"


def establish(request, key):
    credentials = connected_apps.authenticate(key)
    if credentials is None:
        raise PermissionDenied
    user, app = credentials
    request.audit_app = app
    request.session.flush()
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    request.session[SESSION_KEY] = {"id": app.pk, "digest": app.token_digest}


class ConnectedAppSessionMiddleware:
    """Keep app sessions revocable and separate from account administration."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        binding = request.session.get(SESSION_KEY)
        if binding is not None:
            valid = (
                request.user.is_authenticated
                and request.user.is_active
                and not connected_apps.access_expired(request.user)
                and isinstance(binding, dict)
                and ConnectedApp.objects.filter(
                    pk=binding.get("id"),
                    user_id=request.user.pk,
                    token_digest=binding.get("digest"),
                    revoked_at__isnull=True,
                ).exists()
            )
            if not valid:
                logout(request)
                response = JsonResponse({"detail": _("Invalid token.")}, status=401)
                response["Cache-Control"] = "no-store"
                return response
            request.audit_app = ConnectedApp.objects.get(pk=binding["id"])
            path = request.path_info
            blocked = (
                "/api/v2/connected-apps/",
                "/api/v2/audit/",
                "/api/v2/workspace/credentials/",
                "/api/v2/workspace/account/",
                "/api/v2/workspace/resources/users/",
                "/api/v2/workspace/forms/users/",
                "/api/v2/workspace/users/",
                "/api/v2/workspace/password-reset/",
                "/api/v2/session/login/",
            )
            if not path.startswith(("/api/v2/", "/media/")) or path.startswith(blocked):
                return JsonResponse({"detail": _("Permission denied.")}, status=403)
            connected_apps.record_usage(binding["id"], binding["digest"])
        return self.get_response(request)
