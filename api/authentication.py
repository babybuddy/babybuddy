from django.utils.translation import gettext_lazy as _
from django.core.exceptions import PermissionDenied
from rest_framework import authentication, exceptions

from babybuddy.models import access_expired
from babybuddy.connected_apps import authenticate


class TokenAuthentication(authentication.TokenAuthentication):
    """
    Token authentication that also refuses users whose access has expired.
    """

    def authenticate(self, request):
        credentials = super().authenticate(request)
        if credentials is not None:
            from babybuddy.connected_app_models import ConnectedApp

            if isinstance(credentials[1], ConnectedApp):
                request._request.audit_app = credentials[1]
        return credentials

    def authenticate_credentials(self, key):
        try:
            connected = authenticate(key)
        except PermissionDenied:
            raise exceptions.AuthenticationFailed(_("Invalid token."))
        if connected is not None:
            return connected
        user, token = super().authenticate_credentials(key)
        if access_expired(user):
            raise exceptions.AuthenticationFailed(_("Your access has expired."))
        return user, token
