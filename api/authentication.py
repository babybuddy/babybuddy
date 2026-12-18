from django.utils.translation import gettext_lazy as _
from rest_framework import authentication, exceptions

from babybuddy.models import access_expired, activate_user_timezone


class TokenAuthentication(authentication.TokenAuthentication):
    """
    Token authentication that also refuses users whose access has expired.
    """

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if access_expired(user):
            raise exceptions.AuthenticationFailed(_("Your access has expired."))
        # Token authentication runs inside the view, after
        # UserTimezoneMiddleware, so activate the user's timezone here to
        # match session-authenticated requests. The middleware deactivates
        # it when the response finishes.
        activate_user_timezone(user)
        return user, token
