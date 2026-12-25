# -*- coding: utf-8 -*-
import hashlib
import logging
import re
from contextlib import contextmanager
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import Group
from django.core.exceptions import SuspiciousOperation
from django.db import transaction
from django.shortcuts import resolve_url
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

import jwt
from mozilla_django_oidc.auth import OIDCAuthenticationBackend
from mozilla_django_oidc.views import OIDCAuthenticationCallbackView
from requests.exceptions import RequestException

from babybuddy.models import OIDCIdentity, access_expired

LOGGER = logging.getLogger(__name__)

USERNAME_INVALID_CHARS_RE = re.compile(r"[^\w.@+-]+", re.ASCII)

# Tolerated clock difference in seconds between Baby Buddy and the provider.
JWT_LEEWAY = 60

GROUP_MAPPING_SETTINGS = (
    "OIDC_SUPERUSER_GROUPS",
    "OIDC_STAFF_GROUPS",
    "OIDC_STANDARD_GROUPS",
    "OIDC_CAREGIVER_GROUPS",
    "OIDC_READ_ONLY_GROUPS",
)


class OIDCLoginError(Exception):
    """
    An OIDC login that cannot be completed. It is handled by
    `BabyBuddyOIDCCallbackView` and deliberately passes through
    `django.contrib.auth.authenticate`: no password was guessed, so the attempt
    must not count towards the django-axes lockout of the client's IP address.

    :param user_message: Optional explanation to show on the login page.
    """

    def __init__(self, message, user_message=None):
        super().__init__(message)
        self.user_message = user_message


@contextmanager
def _provider_errors():
    """
    Turn connection failures and malformed or expired provider responses into
    `OIDCLoginError`.
    """
    try:
        yield
    except (RequestException, jwt.PyJWTError, KeyError, ValueError) as exc:
        raise OIDCLoginError(f"provider error: {exc!r}") from exc


def group_mapping_configured():
    return any(getattr(settings, name, None) for name in GROUP_MAPPING_SETTINGS)


def build_oidc_logout_url(request):
    """
    Build the OIDC provider end-session redirect URL when configured, or fall
    back to Baby Buddy's standard logout redirect URL.
    """
    endpoint = getattr(settings, "OIDC_OP_LOGOUT_ENDPOINT", "")
    if not endpoint:
        url = resolve_url(settings.LOGOUT_REDIRECT_URL)
        if settings.OIDC_DISABLE_LOCAL_LOGIN:
            # Keep the login page from starting a new OIDC login right away.
            url += "?logged_out=1"
        return url

    parts = urlsplit(endpoint)
    query_params = dict(parse_qsl(parts.query, keep_blank_values=True))
    client_id = getattr(settings, "OIDC_RP_CLIENT_ID", "")
    if client_id:
        query_params["client_id"] = client_id
    query_params["post_logout_redirect_uri"] = request.build_absolute_uri(
        reverse("babybuddy:login")
    )
    return urlunsplit(
        (
            parts.scheme,
            parts.netloc,
            parts.path,
            urlencode(query_params),
            parts.fragment,
        )
    )


def _sanitize_username(raw_value):
    if not raw_value or not isinstance(raw_value, str):
        return ""
    cleaned = USERNAME_INVALID_CHARS_RE.sub("-", raw_value.strip())
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    return cleaned


def _extract_name_parts(claims):
    given = (claims.get("given_name") or "").strip()
    family = (claims.get("family_name") or "").strip()
    if given or family:
        return given, family
    full_name = (claims.get("name") or "").strip()
    if not full_name:
        return "", ""
    parts = full_name.split(None, 1)
    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else ""
    return first_name, last_name


def _extract_groups(claims):
    claim_name = getattr(settings, "OIDC_GROUP_CLAIM", "groups") or "groups"
    raw_groups = claims.get(claim_name)
    if raw_groups is None:
        return set()
    if isinstance(raw_groups, str):
        return {raw_groups.strip()} if raw_groups.strip() else set()
    if isinstance(raw_groups, (list, tuple, set)):
        return {
            str(group).strip()
            for group in raw_groups
            if isinstance(group, str) and group.strip()
        }
    return set()


def _truncate_field(model_cls, field_name, value):
    max_length = model_cls._meta.get_field(field_name).max_length
    if max_length and len(value) > max_length:
        return value[:max_length]
    return value


def sync_user_roles(user, claims):
    """
    Synchronize Baby Buddy roles from OIDC group claims when any group mapping
    setting is configured. If no group mapping settings are configured, leave
    existing permissions and group memberships untouched.

    Role precedence matches Baby Buddy's mutually exclusive role rules:
    superuser/admin > staff > standard > caregiver > read_only > no privileges.
    """
    superuser_groups = set(getattr(settings, "OIDC_SUPERUSER_GROUPS", []))
    staff_groups = set(getattr(settings, "OIDC_STAFF_GROUPS", []))
    standard_groups = set(getattr(settings, "OIDC_STANDARD_GROUPS", []))
    caregiver_groups = set(getattr(settings, "OIDC_CAREGIVER_GROUPS", []))
    read_only_groups = set(getattr(settings, "OIDC_READ_ONLY_GROUPS", []))

    if not group_mapping_configured():
        return

    user_groups = _extract_groups(claims)
    caregiver_group, _ = Group.objects.get_or_create(
        name=settings.BABY_BUDDY["CAREGIVER_GROUP_NAME"]
    )
    read_only_group, _ = Group.objects.get_or_create(
        name=settings.BABY_BUDDY["READ_ONLY_GROUP_NAME"]
    )

    if user_groups & superuser_groups:
        is_staff = True
        is_superuser = True
        target_group = None
    elif user_groups & staff_groups:
        is_staff = True
        is_superuser = True
        target_group = None
    elif user_groups & standard_groups:
        is_staff = False
        is_superuser = True
        target_group = None
    elif user_groups & caregiver_groups:
        is_staff = False
        is_superuser = False
        target_group = caregiver_group
    elif user_groups & read_only_groups:
        is_staff = False
        is_superuser = False
        target_group = read_only_group
    else:
        is_staff = False
        is_superuser = False
        target_group = None

    update_fields = []
    if user.is_staff != is_staff:
        user.is_staff = is_staff
        update_fields.append("is_staff")
    if user.is_superuser != is_superuser:
        user.is_superuser = is_superuser
        update_fields.append("is_superuser")
    if update_fields:
        user.save(update_fields=update_fields)

    if target_group == caregiver_group:
        user.groups.add(caregiver_group)
        user.groups.remove(read_only_group)
    elif target_group == read_only_group:
        user.groups.add(read_only_group)
        user.groups.remove(caregiver_group)
    else:
        user.groups.remove(caregiver_group, read_only_group)


class BabyBuddyOIDCCallbackView(OIDCAuthenticationCallbackView):
    """
    OIDC callback view that resolves named failure URLs, appends an error flag
    to avoid redirect loops when local login is disabled, and ensures a user-
    facing error message is present on failed login attempts.
    """

    @property
    def failure_url(self):
        base_url = resolve_url(
            self.get_settings("LOGIN_REDIRECT_URL_FAILURE", "babybuddy:login")
        )
        parts = urlsplit(base_url)
        query_params = dict(parse_qsl(parts.query, keep_blank_values=True))
        query_params["oidc_error"] = "1"
        return urlunsplit(
            (
                parts.scheme,
                parts.netloc,
                parts.path,
                urlencode(query_params),
                parts.fragment,
            )
        )

    def get(self, request):
        try:
            return super().get(request)
        except OIDCLoginError as exc:
            LOGGER.warning("OIDC login failed: %s", exc)
            if exc.user_message:
                messages.error(request, exc.user_message)
            return self.login_failure()

    def login_failure(self):
        storage = messages.get_messages(self.request)
        has_errors = any(message.level >= messages.ERROR for message in storage)
        storage.used = False
        if not has_errors:
            messages.error(
                self.request,
                _("Unable to sign in with %(provider)s.")
                % {"provider": settings.OIDC_PROVIDER_NAME},
            )
        return super().login_failure()


class BabyBuddyOIDCAuthenticationBackend(OIDCAuthenticationBackend):
    """
    Baby Buddy OIDC authentication backend linking users exclusively via
    OIDCIdentity(issuer, subject) without auto-linking existing local accounts.
    """

    def describe_user_by_claims(self, claims):
        return f"issuer {claims.get('iss')!r} / subject {claims.get('sub')!r}"

    def authenticate(self, request, **kwargs):
        # Only the callback view passes a nonce. Without this check a password
        # login with `code` and `state` in the URL would end up here as well.
        if request is None or "nonce" not in kwargs:
            return None
        user = super().authenticate(request, **kwargs)
        if user is None:
            raise OIDCLoginError("no user could be authenticated")
        return user

    def get_user(self, user_id):
        # The library skips the `is_active` check Django does for every request.
        user = super().get_user(user_id)
        return user if self.user_can_authenticate(user) else None

    def _verify_jws(self, payload, key):
        try:
            return jwt.decode(
                payload,
                key,
                algorithms=[self.OIDC_RP_SIGN_ALGO],
                leeway=JWT_LEEWAY,
                # Checked by `_validate_issuer_and_audience`.
                options={"verify_aud": False},
            )
        except (jwt.DecodeError, jwt.InvalidAlgorithmError) as exc:
            raise SuspiciousOperation("JWS token verification failed.") from exc

    def get_token(self, payload):
        with _provider_errors():
            return super().get_token(payload)

    def _validate_issuer_and_audience(self, payload):
        issuer = payload.get("iss")
        if not isinstance(issuer, str) or not issuer.strip():
            raise SuspiciousOperation("JWT Issuer claim is missing.")
        expected_issuer = (self.get_settings("OIDC_OP_ISSUER", "") or "").strip()
        if expected_issuer and issuer != expected_issuer:
            raise SuspiciousOperation("JWT Issuer verification failed.")

        audience = payload.get("aud")
        if isinstance(audience, str):
            aud_valid = audience == self.OIDC_RP_CLIENT_ID
        elif isinstance(audience, list):
            aud_valid = self.OIDC_RP_CLIENT_ID in audience
            if aud_valid and len(audience) > 1:
                azp = payload.get("azp")
                if azp and azp != self.OIDC_RP_CLIENT_ID:
                    aud_valid = False
        else:
            aud_valid = False

        if not aud_valid:
            raise SuspiciousOperation("JWT Audience verification failed.")

    def verify_token(self, token, **kwargs):
        if not token:
            raise SuspiciousOperation("Missing ID token.")
        with _provider_errors():
            payload = super().verify_token(token, **kwargs)
        self._validate_issuer_and_audience(payload)
        return payload

    def get_userinfo(self, access_token, id_token, payload):
        with _provider_errors():
            user_info = super().get_userinfo(access_token, id_token, payload)
        if not isinstance(user_info, dict):
            raise SuspiciousOperation("Invalid userinfo response.")

        id_sub = payload.get("sub")
        userinfo_sub = user_info.get("sub")
        if id_sub and userinfo_sub and userinfo_sub != id_sub:
            raise SuspiciousOperation("Userinfo sub does not match ID token sub.")

        merged_claims = {}
        group_claim = getattr(settings, "OIDC_GROUP_CLAIM", "groups") or "groups"
        for key in (
            "sub",
            "email",
            "preferred_username",
            "name",
            "given_name",
            "family_name",
            group_claim,
        ):
            if key in payload and payload[key] is not None:
                merged_claims[key] = payload[key]

        merged_claims.update(user_info)

        # Always keep the verified issuer from the ID token (or configured issuer).
        issuer = payload.get("iss") or self.get_settings("OIDC_OP_ISSUER", "")
        if issuer:
            merged_claims["iss"] = issuer

        return merged_claims

    def verify_claims(self, claims):
        subject = claims.get("sub")
        issuer = claims.get("iss")
        if (
            not isinstance(subject, str)
            or not subject.strip()
            or len(subject.strip()) > 255
        ):
            return False
        if (
            not isinstance(issuer, str)
            or not issuer.strip()
            or len(issuer.strip()) > 255
        ):
            return False
        return True

    def filter_users_by_claims(self, claims):
        issuer = (claims.get("iss") or "").strip()
        subject = (claims.get("sub") or "").strip()
        if not issuer or not subject:
            return self.UserModel.objects.none()
        return self.UserModel.objects.filter(
            oidc_identity__issuer=issuer,
            oidc_identity__subject=subject,
        )

    def get_username(self, claims):
        max_length = self.UserModel._meta.get_field(
            self.UserModel.USERNAME_FIELD
        ).max_length
        subject = (claims.get("sub") or "").strip()
        email = (claims.get("email") or "").strip()
        email_local = email.split("@", 1)[0] if "@" in email else ""

        candidates = [
            _sanitize_username(claims.get("preferred_username")),
            _sanitize_username(email_local),
            _sanitize_username(f"oidc-{subject}"),
        ]
        base_username = next((candidate for candidate in candidates if candidate), "")
        if not base_username:
            sub_hash = hashlib.sha256(subject.encode("utf-8")).hexdigest()[:12]
            base_username = f"oidc-{sub_hash}"

        base_username = base_username[:max_length]
        if not self.UserModel.objects.filter(username__iexact=base_username).exists():
            return base_username

        counter = 2
        while counter <= 1000:
            suffix = f"-{counter}"
            candidate = f"{base_username[: max_length - len(suffix)]}{suffix}"
            if not self.UserModel.objects.filter(username__iexact=candidate).exists():
                return candidate
            counter += 1

        sub_hash = hashlib.sha256(subject.encode("utf-8")).hexdigest()[:8]
        suffix = f"-{sub_hash}"
        return f"{base_username[: max_length - len(suffix)]}{suffix}"

    def _apply_profile_claims(self, user, claims):
        update_fields = []

        if "email" in claims and isinstance(claims.get("email"), str):
            email = _truncate_field(self.UserModel, "email", claims["email"].strip())
            if user.email != email:
                user.email = email
                update_fields.append("email")

        if any(key in claims for key in ("given_name", "family_name", "name")):
            first_name, last_name = _extract_name_parts(claims)
            first_name = _truncate_field(self.UserModel, "first_name", first_name)
            last_name = _truncate_field(self.UserModel, "last_name", last_name)
            if user.first_name != first_name:
                user.first_name = first_name
                update_fields.append("first_name")
            if user.last_name != last_name:
                user.last_name = last_name
                update_fields.append("last_name")

        if update_fields:
            user.save(update_fields=update_fields)

    def _check_user_allowed(self, user):
        if not user.is_active:
            raise OIDCLoginError(f"user {user.username} is inactive")
        if access_expired(user):
            raise OIDCLoginError(
                f"access of user {user.username} has expired",
                _("Your access has expired."),
            )

    def _check_group_claim(self, claims):
        """
        Without the group claim it is unknown which role a user should have.
        Refuse the login instead of taking away everybody's role, including the
        administrator's, because of a missing scope. An empty list is valid.
        """
        claim_name = getattr(settings, "OIDC_GROUP_CLAIM", "groups") or "groups"
        if group_mapping_configured() and claims.get(claim_name) is None:
            raise OIDCLoginError(
                f"group mapping is configured, but the provider did not send the "
                f"{claim_name!r} claim; check OIDC_RP_SCOPES and the client's scopes",
                _("The sign-in provider did not send any group information."),
            )

    def create_user(self, claims):
        username = self.get_username(claims)
        email = (
            _truncate_field(self.UserModel, "email", claims["email"].strip())
            if isinstance(claims.get("email"), str)
            else ""
        )
        first_name, last_name = _extract_name_parts(claims)
        first_name = _truncate_field(self.UserModel, "first_name", first_name)
        last_name = _truncate_field(self.UserModel, "last_name", last_name)

        with transaction.atomic():
            user = self.UserModel(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                is_active=True,
                is_staff=False,
                is_superuser=False,
            )
            user.set_unusable_password()
            user.save()

            OIDCIdentity.objects.create(
                user=user,
                issuer=claims["iss"].strip(),
                subject=claims["sub"].strip(),
                last_login=timezone.now(),
            )
            sync_user_roles(user, claims)

        return user

    def update_user(self, user, claims):
        self._apply_profile_claims(user, claims)
        OIDCIdentity.objects.filter(user=user).update(last_login=timezone.now())
        sync_user_roles(user, claims)
        return user

    def get_or_create_user(self, access_token, id_token, payload):
        user_info = self.get_userinfo(access_token, id_token, payload)

        if not self.verify_claims(user_info):
            raise SuspiciousOperation("Claims verification failed")
        self._check_group_claim(user_info)

        users = self.filter_users_by_claims(user_info)
        if len(users) == 1:
            user = users[0]
            self._check_user_allowed(user)
            return self.update_user(user, user_info)
        if len(users) > 1:
            raise SuspiciousOperation("Multiple users returned")
        if self.get_settings("OIDC_CREATE_USER", True):
            return self.create_user(user_info)

        raise OIDCLoginError(
            f"no user with {self.describe_user_by_claims(user_info)} found, and "
            "OIDC_CREATE_USER is False"
        )
