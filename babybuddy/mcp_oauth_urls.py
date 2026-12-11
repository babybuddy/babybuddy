"""Mount only the OAuth endpoints needed by the ChatGPT connector."""

from django.urls import path
from oauth2_provider import views
from .mcp_oauth import Consent, ResourceMetadata

app_name = "oauth2_provider"
root = ".well-known/oauth-protected-resource"
prefix = "api/v2/oauth/"
urlpatterns = [
    path(root, ResourceMetadata.as_view(), name="oauth-resource-metadata"),
    path(root + "/api/v2/mcp", ResourceMetadata.as_view(), name="mcp-resource"),
    path(root + "/api/v2/mcp/", ResourceMetadata.as_view()),
    path(
        ".well-known/oauth-authorization-server",
        views.OAuthServerMetadataView.as_view(),
        name="oauth-server-metadata",
    ),
    path(
        prefix + "register/",
        views.DynamicClientRegistrationView.as_view(),
        name="dcr-register",
    ),
    path(
        prefix + "register/<str:client_id>/",
        views.DynamicClientRegistrationManagementView.as_view(
            http_method_names=["get", "delete"]
        ),
        name="dcr-register-management",
    ),
    path(prefix + "authorize/", Consent.as_view(), name="authorize"),
    path(prefix + "token/", views.TokenView.as_view(), name="token"),
    path(prefix + "revoke/", views.RevokeTokenView.as_view(), name="revoke-token"),
    path(
        prefix + "connections/",
        views.AuthorizedTokensListView.as_view(),
        name="authorized-token-list",
    ),
    path(
        prefix + "connections/<int:pk>/revoke/",
        views.AuthorizedTokenDeleteView.as_view(),
        name="authorized-token-delete",
    ),
]
