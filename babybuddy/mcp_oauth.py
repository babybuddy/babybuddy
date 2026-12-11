"""OAuth discovery and access policy for the read-only MCP resource."""

import json
import re
import secrets

from django.core.cache import cache
from django.http import JsonResponse
from django.urls import reverse
from oauth2_provider.oauth2_backends import get_oauthlib_core
from oauth2_provider.views import AuthorizationView, OAuthProtectedResourceMetadataView

from babybuddy.models import access_expired

SCOPE = "mcp.read"
PREFIX = "bb_mcp_"


class ChatGPTRegistration:
    """Accept code-flow registrations with exact OpenAI-owned callbacks."""

    def has_permission(self, request):
        if request.user.is_authenticated or len(request.body) > 16384:
            return False
        try:
            data = json.loads(request.body)
        except (ValueError, UnicodeDecodeError):
            return False
        if not isinstance(data, dict):
            return False
        redirects = data.get("redirect_uris")
        grants = data.get("grant_types", ["authorization_code"])
        return (
            isinstance(redirects, list)
            and 1 <= len(redirects) <= 4
            and all(
                isinstance(uri, str)
                and re.fullmatch(
                    r"https://chatgpt\.com/(?:connector_platform_oauth_redirect|connector/oauth/[A-Za-z0-9_-]+)",
                    uri,
                )
                for uri in redirects
            )
            and isinstance(grants, list)
            and "authorization_code" in grants
            and all(
                grant in ("authorization_code", "refresh_token") for grant in grants
            )
            and cache.add(
                "mcp:chatgpt:registration:" + str(request.META.get("REMOTE_ADDR")),
                True,
                timeout=2,
            )
        )


class Consent(AuthorizationView):
    def dispatch(self, request, *args, **kwargs):
        if "connected_app" in request.session:
            return JsonResponse({"error": "access_denied"}, status=403)
        resource = request.build_absolute_uri(reverse("api-v2:mcp"))
        params = request.POST if request.method == "POST" else request.GET
        if params.getlist("resource") not in ([resource], [resource.rstrip("/")]):
            return JsonResponse({"error": "invalid_target"}, status=400)
        return super().dispatch(request, *args, **kwargs)


class ResourceMetadata(OAuthProtectedResourceMetadataView):
    def get_resource(self, request, *args, **kwargs):
        path = reverse("api-v2:mcp")
        if request.path.endswith("/mcp"):
            path = path.rstrip("/")
        return request.build_absolute_uri(path)


def access_token(request):
    return PREFIX + secrets.token_urlsafe(32)


def authenticate(request):
    valid, context = get_oauthlib_core().verify_request(request, [SCOPE])
    if (
        not valid
        or not context.user
        or not context.user.is_active
        or access_expired(context.user)
    ):
        return None
    if request.build_absolute_uri(request.path) not in (
        context.access_token.resource or []
    ):
        return None
    request.mcp_delegated = True
    return context.user


class MissingCredential(Exception):
    pass


def challenge(request, exc):
    suffix = "/" if request.path.endswith("/") else ""
    url = request.build_absolute_uri(reverse("oauth2_provider:mcp-resource") + suffix)
    return JsonResponse(
        {"error": "invalid_token"},
        status=401,
        headers={
            "WWW-Authenticate": f'Bearer resource_metadata="{url}", scope="{SCOPE}"',
            "Cache-Control": "no-store",
        },
    )
