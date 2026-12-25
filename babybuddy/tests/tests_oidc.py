# -*- coding: utf-8 -*-
import importlib
import json
import time
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

import jwt
import requests
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.messages import get_messages
from django.core.exceptions import ImproperlyConfigured, SuspiciousOperation
from django.core.management import call_command
from django.test import Client as HttpClient, TestCase, override_settings
from django.test.utils import override_script_prefix
from django.urls import clear_url_caches, include, path, reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

import babybuddy.urls
from babybuddy.models import OIDCIdentity
from babybuddy.oidc import (
    BabyBuddyOIDCAuthenticationBackend,
    BabyBuddyOIDCCallbackView,
)
from core.models import Child, Timer
from babybuddy.settings.base import validate_oidc_settings

# Dedicated URLconf with OIDC routes enabled for tests overriding OIDC_ENABLED=True.
urlpatterns = list(babybuddy.urls.urlpatterns) + [
    path("oidc/", include("mozilla_django_oidc.urls")),
]

OIDC_TEST_ISSUER = "https://auth.example.com"
OIDC_TEST_SETTINGS = {
    "ROOT_URLCONF": __name__,
    "OIDC_ENABLED": True,
    "OIDC_PROVIDER_NAME": "Authelia",
    "OIDC_OP_ISSUER": OIDC_TEST_ISSUER,
    "OIDC_OP_AUTHORIZATION_ENDPOINT": f"{OIDC_TEST_ISSUER}/api/oidc/authorization",
    "OIDC_OP_TOKEN_ENDPOINT": f"{OIDC_TEST_ISSUER}/api/oidc/token",
    "OIDC_OP_USER_ENDPOINT": f"{OIDC_TEST_ISSUER}/api/oidc/userinfo",
    "OIDC_OP_JWKS_ENDPOINT": f"{OIDC_TEST_ISSUER}/jwks.json",
    "OIDC_OP_LOGOUT_ENDPOINT": "",
    "OIDC_RP_CLIENT_ID": "babybuddy-test-client",
    "OIDC_RP_CLIENT_SECRET": "super-secret-value",
    "OIDC_RP_SIGN_ALGO": "RS256",
    "OIDC_RP_SCOPES": "openid profile email groups",
    "OIDC_CREATE_USER": True,
    "OIDC_VERIFY_SSL": True,
    "OIDC_TOKEN_USE_BASIC_AUTH": True,
    "OIDC_USE_PKCE": True,
    "OIDC_PKCE_CODE_CHALLENGE_METHOD": "S256",
    "OIDC_DISABLE_LOCAL_LOGIN": False,
    "OIDC_GROUP_CLAIM": "groups",
    "OIDC_SUPERUSER_GROUPS": [],
    "OIDC_STAFF_GROUPS": [],
    "OIDC_STANDARD_GROUPS": [],
    "OIDC_CAREGIVER_GROUPS": [],
    "OIDC_READ_ONLY_GROUPS": [],
    "AUTHENTICATION_BACKENDS": [
        "axes.backends.AxesBackend",
        "django.contrib.auth.backends.ModelBackend",
        "babybuddy.oidc.BabyBuddyOIDCAuthenticationBackend",
    ],
}


def _generate_rsa_keypair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(
        jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key())
    )
    public_jwk["kid"] = "test-key-1"
    public_jwk["alg"] = "RS256"
    public_jwk["use"] = "sig"
    return private_key, {"keys": [public_jwk]}


def _mock_json_response(payload, status_code=200, content_type="application/json"):
    response = Mock()
    response.status_code = status_code
    response.headers = {"content-type": content_type}
    response.json.return_value = payload
    response.text = json.dumps(payload)
    response.url = "https://auth.example.com/mock"
    response.raise_for_status.return_value = None
    return response


class OIDCConfigValidationTestCase(TestCase):
    def test_validate_oidc_settings_missing_required(self):
        with self.assertRaises(ImproperlyConfigured) as ctx:
            validate_oidc_settings({"OIDC_RP_CLIENT_ID": "babybuddy"})
        message = str(ctx.exception)
        self.assertIn("OIDC_OP_AUTHORIZATION_ENDPOINT", message)
        self.assertIn("OIDC_OP_TOKEN_ENDPOINT", message)
        self.assertIn("OIDC_OP_USER_ENDPOINT", message)
        self.assertIn("OIDC_OP_JWKS_ENDPOINT", message)
        self.assertIn("OIDC_RP_CLIENT_SECRET", message)
        self.assertNotIn("OIDC_RP_CLIENT_ID", message)

    def test_validate_oidc_settings_complete(self):
        validate_oidc_settings(
            {
                "OIDC_OP_AUTHORIZATION_ENDPOINT": "https://auth.example.com/auth",
                "OIDC_OP_TOKEN_ENDPOINT": "https://auth.example.com/token",
                "OIDC_OP_USER_ENDPOINT": "https://auth.example.com/userinfo",
                "OIDC_OP_JWKS_ENDPOINT": "https://auth.example.com/jwks.json",
                "OIDC_RP_CLIENT_ID": "babybuddy",
                "OIDC_RP_CLIENT_SECRET": "secret",
            }
        )

    def test_urls_conditionally_mount_oidc(self):
        try:
            with override_settings(OIDC_ENABLED=True):
                reloaded = importlib.reload(babybuddy.urls)
                self.assertTrue(
                    any(
                        getattr(p.pattern, "_route", None) == "oidc/"
                        for p in reloaded.urlpatterns
                    )
                )
        finally:
            with override_settings(OIDC_ENABLED=False):
                reloaded = importlib.reload(babybuddy.urls)
            clear_url_caches()
            self.assertFalse(
                any(
                    getattr(p.pattern, "_route", None) == "oidc/"
                    for p in reloaded.urlpatterns
                )
            )


class OIDCDisabledTestCase(TestCase):
    def setUp(self):
        call_command("migrate", verbosity=0)
        self.client = HttpClient()
        self.user = get_user_model().objects.create_user(
            username="localuser",
            password="localpassword123",
            is_superuser=True,
        )

    def test_oidc_urls_not_mounted_when_disabled(self):
        self.assertEqual(self.client.get("/oidc/authenticate/").status_code, 404)
        self.assertEqual(self.client.get("/oidc/callback/").status_code, 404)

    def test_login_page_hides_sso_button_and_local_login_works(self):
        response = self.client.get(reverse("babybuddy:login"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="oidc-login"')
        self.assertContains(response, 'name="login"')

        login_response = self.client.post(
            reverse("babybuddy:login"),
            {"username": "localuser", "password": "localpassword123"},
        )
        self.assertEqual(login_response.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)


@override_settings(**OIDC_TEST_SETTINGS)
class OIDCFlowTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.private_key, cls.jwks = _generate_rsa_keypair()

    def setUp(self):
        call_command("migrate", verbosity=0)
        self.client = HttpClient()

    def _build_id_token(self, nonce, overrides=None):
        now = int(time.time())
        payload = {
            "iss": OIDC_TEST_ISSUER,
            "sub": "sub-123",
            "aud": OIDC_TEST_SETTINGS["OIDC_RP_CLIENT_ID"],
            "iat": now,
            "exp": now + 300,
            "nonce": nonce,
        }
        if overrides:
            payload.update(overrides)
        return jwt.encode(
            payload,
            self.private_key,
            algorithm="RS256",
            headers={"kid": "test-key-1"},
        )

    def _start_oidc_login(self, next_url=None):
        init_url = reverse("oidc_authentication_init")
        if next_url:
            init_url = f"{init_url}?next={next_url}"
        response = self.client.get(init_url)
        self.assertEqual(response.status_code, 302)
        parsed = urlsplit(response["Location"])
        query = parse_qs(parsed.query)
        state = query["state"][0]
        nonce = query["nonce"][0]
        return response, parsed, query, state, nonce

    def _complete_oidc_callback(
        self,
        state,
        nonce,
        userinfo,
        id_token_overrides=None,
        code="auth-code-123",
    ):
        id_token = self._build_id_token(nonce=nonce, overrides=id_token_overrides)
        token_response = _mock_json_response(
            {
                "access_token": "access-token-xyz",
                "id_token": id_token,
                "token_type": "Bearer",
            }
        )
        jwks_response = _mock_json_response(self.jwks)
        userinfo_response = _mock_json_response(userinfo)

        def fake_get(url, *args, **kwargs):
            if url == settings.OIDC_OP_JWKS_ENDPOINT:
                return jwks_response
            if url == settings.OIDC_OP_USER_ENDPOINT:
                return userinfo_response
            raise AssertionError(f"Unexpected GET URL: {url}")

        with (
            patch(
                "mozilla_django_oidc.auth.requests.post", return_value=token_response
            ) as mock_post,
            patch("mozilla_django_oidc.auth.requests.get", side_effect=fake_get),
        ):
            response = self.client.get(
                reverse("oidc_authentication_callback"),
                {"state": state, "code": code},
            )
        return response, mock_post

    def test_login_page_shows_sso_button_and_local_login_still_works(self):
        get_user_model().objects.create_user(
            username="localuser",
            password="localpassword123",
            is_superuser=True,
        )
        response = self.client.get(reverse("babybuddy:login") + "?next=/welcome/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sign in with Authelia")
        self.assertContains(response, 'name="login"')
        self.assertContains(response, "Forgot your password?")
        self.assertContains(response, "/oidc/authenticate/?next=/welcome/")

        # Local login remains functional when OIDC_DISABLE_LOCAL_LOGIN=False.
        local_resp = self.client.post(
            reverse("babybuddy:login"),
            {"username": "localuser", "password": "localpassword123"},
        )
        self.assertEqual(local_resp.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)

    def test_authenticate_redirects_with_state_nonce_and_pkce(self):
        _, parsed, query, state, nonce = self._start_oidc_login(next_url="/welcome/")
        self.assertEqual(
            f"{parsed.scheme}://{parsed.netloc}{parsed.path}",
            OIDC_TEST_SETTINGS["OIDC_OP_AUTHORIZATION_ENDPOINT"],
        )
        self.assertEqual(query["client_id"], [OIDC_TEST_SETTINGS["OIDC_RP_CLIENT_ID"]])
        self.assertEqual(query["response_type"], ["code"])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertTrue(query["code_challenge"][0])
        self.assertIn(state, self.client.session["oidc_states"])
        self.assertEqual(self.client.session["oidc_states"][state]["nonce"], nonce)
        self.assertTrue(self.client.session["oidc_states"][state]["code_verifier"])

    def test_first_login_provisions_user_and_oidc_identity_without_privileges(self):
        _, _, _, state, nonce = self._start_oidc_login()
        response, mock_post = self._complete_oidc_callback(
            state,
            nonce,
            userinfo={
                "sub": "sub-123",
                "preferred_username": "alice",
                "email": "alice@example.com",
                "given_name": "Alice",
                "family_name": "Smith",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("babybuddy:root-router"))

        # Verify HTTP Basic Auth and PKCE code_verifier were sent to token endpoint.
        _, post_kwargs = mock_post.call_args
        self.assertIsNotNone(post_kwargs["auth"])
        self.assertIn("code_verifier", post_kwargs["data"])
        self.assertNotIn("client_secret", post_kwargs["data"])

        user = get_user_model().objects.get(username="alice")
        self.assertEqual(user.email, "alice@example.com")
        self.assertEqual(user.first_name, "Alice")
        self.assertEqual(user.last_name, "Smith")
        self.assertFalse(user.has_usable_password())
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.groups.count(), 0)

        identity = OIDCIdentity.objects.get(user=user)
        self.assertEqual(identity.issuer, OIDC_TEST_ISSUER)
        self.assertEqual(identity.subject, "sub-123")
        self.assertIsNotNone(identity.last_login)
        self.assertEqual(str(user.pk), self.client.session["_auth_user_id"])

    def test_repeat_login_reuses_user_and_updates_profile_not_username(self):
        initial_count = get_user_model().objects.count()
        _, _, _, state1, nonce1 = self._start_oidc_login()
        self._complete_oidc_callback(
            state1,
            nonce1,
            userinfo={
                "sub": "sub-repeat",
                "preferred_username": "initial_name",
                "email": "old@example.com",
                "name": "Old Name",
            },
            id_token_overrides={"sub": "sub-repeat"},
        )
        user = get_user_model().objects.get(username="initial_name")
        self.assertEqual(user.first_name, "Old")
        self.assertEqual(user.last_name, "Name")
        self.client.logout()

        _, _, _, state2, nonce2 = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state2,
            nonce2,
            userinfo={
                "sub": "sub-repeat",
                "preferred_username": "renamed_at_provider",
                "email": "new@example.com",
                "given_name": "Updated",
                "family_name": "Person",
            },
            id_token_overrides={"sub": "sub-repeat"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(get_user_model().objects.count(), initial_count + 1)
        user.refresh_from_db()
        self.assertEqual(user.username, "initial_name")
        self.assertEqual(user.email, "new@example.com")
        self.assertEqual(user.first_name, "Updated")
        self.assertEqual(user.last_name, "Person")

    def test_existing_local_user_is_not_auto_linked_and_collision_gets_suffix(self):
        initial_count = get_user_model().objects.count()
        local_user = get_user_model().objects.create_user(
            username="alice",
            email="alice@example.com",
            password="localpassword123",
            is_staff=True,
            is_superuser=True,
        )

        _, _, _, state, nonce = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state,
            nonce,
            userinfo={
                "sub": "sub-new-alice",
                "preferred_username": "alice",
                "email": "alice@example.com",
            },
            id_token_overrides={"sub": "sub-new-alice"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(get_user_model().objects.count(), initial_count + 2)
        self.assertFalse(OIDCIdentity.objects.filter(user=local_user).exists())

        oidc_user = OIDCIdentity.objects.get(subject="sub-new-alice").user
        self.assertEqual(oidc_user.username, "alice-2")
        self.assertFalse(oidc_user.is_staff)
        self.assertFalse(oidc_user.is_superuser)
        self.assertEqual(str(oidc_user.pk), self.client.session["_auth_user_id"])

    def test_username_sanitization_and_fallbacks(self):
        backend = BabyBuddyOIDCAuthenticationBackend()
        self.assertEqual(
            backend.get_username({"sub": "1", "preferred_username": "Alice Smith!"}),
            "Alice-Smith",
        )
        self.assertEqual(
            backend.get_username({"sub": "2", "email": "bob.jones@example.com"}),
            "bob.jones",
        )
        self.assertEqual(
            backend.get_username({"sub": "abc123"}),
            "oidc-abc123",
        )

    def test_two_oidc_subjects_with_same_preferred_username_get_unique_names(self):
        for sub in ("sub-one", "sub-two"):
            client = HttpClient()
            self.client = client
            _, _, _, state, nonce = self._start_oidc_login()
            response, _ = self._complete_oidc_callback(
                state,
                nonce,
                userinfo={"sub": sub, "preferred_username": "parent"},
                id_token_overrides={"sub": sub},
            )
            self.assertEqual(response.status_code, 302)

        usernames = set(OIDCIdentity.objects.values_list("user__username", flat=True))
        self.assertEqual(usernames, {"parent", "parent-2"})

    @override_settings(OIDC_CREATE_USER=False)
    def test_create_user_disabled_denies_unknown_user(self):
        initial_count = get_user_model().objects.count()
        _, _, _, state, nonce = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "sub-unknown", "preferred_username": "ghost"},
            id_token_overrides={"sub": "sub-unknown"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/?oidc_error=1", response["Location"])
        self.assertEqual(get_user_model().objects.count(), initial_count)
        self.assertEqual(OIDCIdentity.objects.count(), 0)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_missing_sub_denies_login(self):
        initial_count = get_user_model().objects.count()
        _, _, _, state, nonce = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"preferred_username": "nosub", "email": "nosub@example.com"},
            id_token_overrides={"sub": ""},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/?oidc_error=1", response["Location"])
        self.assertEqual(get_user_model().objects.count(), initial_count)
        self.assertEqual(OIDCIdentity.objects.count(), 0)

    def test_userinfo_sub_mismatch_denies_login(self):
        initial_count = get_user_model().objects.count()
        _, _, _, state, nonce = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "different-sub", "preferred_username": "attacker"},
            id_token_overrides={"sub": "expected-sub"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/?oidc_error=1", response["Location"])
        self.assertEqual(get_user_model().objects.count(), initial_count)
        self.assertEqual(OIDCIdentity.objects.count(), 0)

    def test_invalid_state_rejected(self):
        _, _, _, _, _ = self._start_oidc_login()
        response = self.client.get(
            reverse("oidc_authentication_callback"),
            {"state": "wrong-state", "code": "auth-code-123"},
        )
        self.assertEqual(response.status_code, 400)

    def test_invalid_nonce_rejected(self):
        _, _, _, state, _ = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state,
            nonce="wrong-nonce",
            userinfo={"sub": "sub-123"},
        )
        self.assertEqual(response.status_code, 400)

    def test_invalid_issuer_rejected(self):
        _, _, _, state, nonce = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "sub-123"},
            id_token_overrides={"iss": "https://evil.example.com"},
        )
        self.assertEqual(response.status_code, 400)

    def test_invalid_audience_rejected(self):
        _, _, _, state, nonce = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "sub-123"},
            id_token_overrides={"aud": "other-client-id"},
        )
        self.assertEqual(response.status_code, 400)

    def test_inactive_user_denied_login(self):
        user = get_user_model().objects.create_user(
            username="inactive", email="old@example.com", is_active=False
        )
        OIDCIdentity.objects.create(
            user=user, issuer=OIDC_TEST_ISSUER, subject="sub-inactive"
        )

        _, _, _, state, nonce = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "sub-inactive", "email": "new@example.com"},
            id_token_overrides={"sub": "sub-inactive"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/?oidc_error=1", response["Location"])
        self.assertNotIn("_auth_user_id", self.client.session)
        user.refresh_from_db()
        self.assertEqual(user.email, "old@example.com")

    def test_expired_access_user_denied_login(self):
        user = get_user_model().objects.create_user(
            username="expired-oidc", email="old@example.com", is_active=True
        )
        user.settings.access_expires = timezone.now() - timezone.timedelta(minutes=5)
        user.settings.save()
        OIDCIdentity.objects.create(
            user=user, issuer=OIDC_TEST_ISSUER, subject="sub-expired"
        )

        _, _, _, state, nonce = self._start_oidc_login()
        response, _ = self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "sub-expired", "email": "new@example.com"},
            id_token_overrides={"sub": "sub-expired"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/?oidc_error=1", response["Location"])
        self.assertNotIn("_auth_user_id", self.client.session)
        msgs = [str(m) for m in get_messages(response.wsgi_request)]
        self.assertIn("Your access has expired.", msgs)
        user.refresh_from_db()
        self.assertEqual(user.email, "old@example.com")

    def test_provider_error_callback_redirects_to_login_with_error(self):
        _, _, _, state, _ = self._start_oidc_login()
        response = self.client.get(
            reverse("oidc_authentication_callback"),
            {"error": "access_denied", "state": state},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/?oidc_error=1", response["Location"])
        self.assertNotIn(state, self.client.session.get("oidc_states", {}))

    @override_settings(
        OIDC_SUPERUSER_GROUPS=["bb-admins"],
        OIDC_STAFF_GROUPS=["bb-staff"],
        OIDC_STANDARD_GROUPS=["bb-parents"],
        OIDC_CAREGIVER_GROUPS=["bb-caregivers"],
        OIDC_READ_ONLY_GROUPS=["bb-readonly"],
    )
    def test_group_mapping_precedence_and_revocation(self):
        custom_group = Group.objects.create(name="custom-unrelated-group")
        caregiver_group = Group.objects.get(
            name=settings.BABY_BUDDY["CAREGIVER_GROUP_NAME"]
        )
        readonly_group = Group.objects.get(
            name=settings.BABY_BUDDY["READ_ONLY_GROUP_NAME"]
        )

        # 1. Read-only login
        _, _, _, state, nonce = self._start_oidc_login()
        self._complete_oidc_callback(
            state,
            nonce,
            userinfo={
                "sub": "sub-roles",
                "preferred_username": "roleuser",
                "groups": ["bb-readonly"],
            },
            id_token_overrides={"sub": "sub-roles"},
        )
        user = get_user_model().objects.get(username="roleuser")
        user.groups.add(custom_group)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertIn(readonly_group, user.groups.all())
        self.assertNotIn(caregiver_group, user.groups.all())
        self.client.logout()

        # 2. Both caregiver and readonly -> caregiver wins (mutually exclusive)
        _, _, _, state, nonce = self._start_oidc_login()
        self._complete_oidc_callback(
            state,
            nonce,
            userinfo={
                "sub": "sub-roles",
                "groups": ["bb-caregivers", "bb-readonly"],
            },
            id_token_overrides={"sub": "sub-roles"},
        )
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertIn(caregiver_group, user.groups.all())
        self.assertNotIn(readonly_group, user.groups.all())
        self.assertIn(custom_group, user.groups.all())
        self.client.logout()

        # 3. Standard parent group -> is_superuser=True, is_staff=False, no restricted groups
        _, _, _, state, nonce = self._start_oidc_login()
        self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "sub-roles", "groups": ["bb-parents", "bb-caregivers"]},
            id_token_overrides={"sub": "sub-roles"},
        )
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertNotIn(caregiver_group, user.groups.all())
        self.assertNotIn(readonly_group, user.groups.all())
        self.client.logout()

        # 4. Staff + caregiver -> staff wins (mutually exclusive with caregiver)
        _, _, _, state, nonce = self._start_oidc_login()
        self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "sub-roles", "groups": ["bb-staff", "bb-caregivers"]},
            id_token_overrides={"sub": "sub-roles"},
        )
        user.refresh_from_db()
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertNotIn(caregiver_group, user.groups.all())
        self.client.logout()

        # 5. Removed from all mapped groups -> managed roles revoked, custom group kept
        _, _, _, state, nonce = self._start_oidc_login()
        self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "sub-roles", "groups": ["unrelated"]},
            id_token_overrides={"sub": "sub-roles"},
        )
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertNotIn(caregiver_group, user.groups.all())
        self.assertNotIn(readonly_group, user.groups.all())
        self.assertIn(custom_group, user.groups.all())

    def test_no_group_mapping_leaves_manual_roles_untouched(self):
        user = get_user_model().objects.create_user(
            username="manual-staff", is_staff=True, is_superuser=True
        )
        OIDCIdentity.objects.create(
            user=user, issuer=OIDC_TEST_ISSUER, subject="sub-manual"
        )
        _, _, _, state, nonce = self._start_oidc_login()
        self._complete_oidc_callback(
            state,
            nonce,
            userinfo={"sub": "sub-manual", "groups": []},
            id_token_overrides={"sub": "sub-manual"},
        )
        user.refresh_from_db()
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    @override_settings(OIDC_DISABLE_LOCAL_LOGIN=True)
    def test_disable_local_login_redirects_and_blocks_post_without_loop(self):
        # GET /login/ redirects directly to OIDC init preserving next
        response = self.client.get(reverse("babybuddy:login") + "?next=/welcome/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response["Location"],
            reverse("oidc_authentication_init") + "?next=%2Fwelcome%2F",
        )

        # GET /login/?oidc_error=1 renders page without looping and hides local form
        error_page = self.client.get(reverse("babybuddy:login") + "?oidc_error=1")
        self.assertEqual(error_page.status_code, 200)
        self.assertContains(error_page, "Sign in with Authelia")
        self.assertNotContains(error_page, 'name="login"')
        self.assertNotContains(error_page, "Forgot your password?")

        # Logging out does not start a new login right away.
        self.client.force_login(
            get_user_model().objects.create_user(username="leaving")
        )
        logout = self.client.post(reverse("babybuddy:logout"))
        self.assertEqual(logout["Location"], "/login/?logged_out=1")
        self.assertNotIn("_auth_user_id", self.client.session)
        logged_out_page = self.client.get(logout["Location"])
        self.assertEqual(logged_out_page.status_code, 200)
        self.assertContains(logged_out_page, "Sign in with Authelia")

        # POST /login/ is rejected
        post_resp = self.client.post(
            reverse("babybuddy:login"),
            {"username": "admin", "password": "secret"},
        )
        self.assertEqual(post_resp.status_code, 403)

    def test_password_login_views_follow_disable_local_login(self):
        credentials = {"username": "localadmin", "password": "localpassword123"}
        get_user_model().objects.create_superuser(**credentials)

        for url in ("/admin/login/", "/api/auth/login/"):
            with self.subTest(url=url, disabled=True):
                client = HttpClient()
                with override_settings(OIDC_DISABLE_LOCAL_LOGIN=True):
                    page = client.get(url, {"next": "/admin/"})
                    response = client.post(url, credentials)
                self.assertRedirects(
                    page,
                    "/login/?next=%2Fadmin%2F",
                    fetch_redirect_response=False,
                )
                self.assertEqual(response.status_code, 403)
                self.assertNotIn("_auth_user_id", client.session)
            with self.subTest(url=url, disabled=False):
                client = HttpClient()
                response = client.post(url, {**credentials, "next": "/welcome/"})
                self.assertEqual(response.status_code, 302)
                self.assertIn("_auth_user_id", client.session)

    def assertLoginRefused(self, response):
        self.assertRedirects(
            response, "/login/?oidc_error=1", fetch_redirect_response=False
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_deactivated_user_loses_session(self):
        _, _, _, state, nonce = self._start_oidc_login()
        self._complete_oidc_callback(state, nonce, userinfo={"sub": "sub-123"})
        self.assertEqual(self.client.get("/user/settings/").status_code, 200)

        get_user_model().objects.filter(oidc_identity__subject="sub-123").update(
            is_active=False
        )
        self.assertRedirects(
            self.client.get("/user/settings/"),
            "/login/?next=/user/settings/",
            fetch_redirect_response=False,
        )

    def test_provider_failures_show_login_error(self):
        callback = reverse("oidc_authentication_callback")
        not_json = _mock_json_response({})
        not_json.json.side_effect = requests.exceptions.JSONDecodeError("bad", "", 0)
        cases = {
            "unreachable": {"side_effect": requests.exceptions.ConnectionError()},
            "timeout": {"side_effect": requests.exceptions.Timeout()},
            "http error": {"return_value": _mock_json_response({}, status_code=401)},
            "not json": {"return_value": not_json},
        }
        for name, behavior in cases.items():
            with self.subTest(name):
                _, _, _, state, _ = self._start_oidc_login()
                with patch("mozilla_django_oidc.auth.requests.post", **behavior):
                    response = self.client.get(callback, {"state": state, "code": "x"})
                self.assertLoginRefused(response)
                self.assertContains(
                    self.client.get(response["Location"]),
                    "Unable to sign in with Authelia.",
                )

    def test_clock_difference(self):
        now = int(time.time())
        for name, overrides, accepted in (
            ("provider slightly ahead", {"iat": now + 30}, True),
            ("just expired", {"iat": now - 330, "exp": now - 30}, True),
            ("expired", {"iat": now - 900, "exp": now - 600}, False),
            ("far in the future", {"iat": now + 600, "exp": now + 900}, False),
        ):
            with self.subTest(name):
                self.client = HttpClient()
                _, _, _, state, nonce = self._start_oidc_login()
                response, _ = self._complete_oidc_callback(
                    state,
                    nonce,
                    userinfo={"sub": "sub-123"},
                    id_token_overrides=overrides,
                )
                if accepted:
                    self.assertIn("_auth_user_id", self.client.session)
                else:
                    self.assertLoginRefused(response)

    def test_invalid_signature_or_algorithm_rejected(self):
        other_key, _ = _generate_rsa_keypair()
        for name, key, algorithm in (
            ("signature", other_key, "RS256"),
            ("algorithm", "x" * 64, "HS256"),
        ):
            with self.subTest(name):
                _, _, _, state, nonce = self._start_oidc_login()
                token = jwt.encode(
                    jwt.decode(
                        self._build_id_token(nonce), options={"verify_signature": False}
                    ),
                    key,
                    algorithm=algorithm,
                    headers={"kid": "test-key-1"},
                )
                with patch.object(self, "_build_id_token", return_value=token):
                    response, _ = self._complete_oidc_callback(
                        state, nonce, userinfo={"sub": "sub-123"}
                    )
                self.assertEqual(response.status_code, 400)
                self.assertNotIn("_auth_user_id", self.client.session)

    @override_settings(AXES_ENABLED=True, OIDC_CREATE_USER=False)
    def test_refused_oidc_logins_do_not_lock_out_password_login(self):
        credentials = {"username": "localuser", "password": "localpassword123"}
        get_user_model().objects.create_user(**credentials)
        for _attempt in range(settings.AXES_FAILURE_LIMIT + 1):
            _, _, _, state, nonce = self._start_oidc_login()
            response, _ = self._complete_oidc_callback(
                state, nonce, userinfo={"sub": "sub-123"}
            )
            self.assertLoginRefused(response)

        response = self.client.post(reverse("babybuddy:login"), credentials)
        self.assertEqual(response.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)

    def test_password_login_never_reaches_the_provider(self):
        with patch("mozilla_django_oidc.auth.requests.post") as mock_post:
            response = self.client.post(
                "/login/?code=x&state=y", {"username": "nobody", "password": "wrong"}
            )
        self.assertEqual(response.status_code, 200)
        mock_post.assert_not_called()

    @override_settings(OIDC_STAFF_GROUPS=["bb-staff"])
    def test_missing_group_claim_refuses_login_and_keeps_role(self):
        user = get_user_model().objects.create_superuser(username="boss")
        OIDCIdentity.objects.create(
            user=user, issuer=OIDC_TEST_ISSUER, subject="sub-123"
        )
        for claims in ({}, {"groups": None}):
            with self.subTest(claims):
                _, _, _, state, nonce = self._start_oidc_login()
                response, _ = self._complete_oidc_callback(
                    state, nonce, userinfo={"sub": "sub-123", **claims}
                )
                self.assertLoginRefused(response)
                self.assertContains(
                    self.client.get(response["Location"]),
                    "did not send any group information",
                )
                user.refresh_from_db()
                self.assertTrue(user.is_staff)
                self.assertTrue(user.is_superuser)

        # An empty list is an answer: the user is in no group.
        _, _, _, state, nonce = self._start_oidc_login()
        self._complete_oidc_callback(
            state, nonce, userinfo={"sub": "sub-123", "groups": []}
        )
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_failure_url_includes_script_name(self):
        with override_script_prefix("/babybuddy/"):
            self.assertEqual(
                BabyBuddyOIDCCallbackView().failure_url,
                "/babybuddy/login/?oidc_error=1",
            )

    def test_new_user_without_role_sees_no_children(self):
        for name in ("Firstkid", "Secondkid"):
            child = Child.objects.create(
                first_name=name, last_name="Hidden", birth_date=timezone.localdate()
            )
        _, _, _, state, nonce = self._start_oidc_login()
        self._complete_oidc_callback(state, nonce, userinfo={"sub": "sub-123"})
        user = get_user_model().objects.get(oidc_identity__subject="sub-123")
        Timer.objects.create(user=user, child=child)

        self.assertRedirects(self.client.get("/dashboard/"), "/welcome/")
        for url, status in (
            ("/welcome/", 200),
            ("/user/settings/", 200),
            ("/timeline/", 403),
        ):
            with self.subTest(url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, status)
                for name in ("Firstkid", "Secondkid"):
                    self.assertNotContains(response, name, status_code=status)

    def test_logout_post_only_and_optional_op_logout_redirect(self):
        user = get_user_model().objects.create_user(
            username="logoutuser", is_superuser=True
        )
        self.client.force_login(user)

        # GET /logout/ remains 405
        self.assertEqual(self.client.get(reverse("babybuddy:logout")).status_code, 405)

        # Without OIDC_OP_LOGOUT_ENDPOINT -> standard redirect to /login/
        resp = self.client.post(reverse("babybuddy:logout"))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp["Location"], reverse("babybuddy:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

        # With OIDC_OP_LOGOUT_ENDPOINT -> redirects to provider end-session endpoint
        self.client.force_login(user)
        with override_settings(
            OIDC_OP_LOGOUT_ENDPOINT="https://auth.example.com/api/oidc/end-session"
        ):
            op_resp = self.client.post(reverse("babybuddy:logout"))
        self.assertEqual(op_resp.status_code, 302)
        parsed = urlsplit(op_resp["Location"])
        query = parse_qs(parsed.query)
        self.assertEqual(
            f"{parsed.scheme}://{parsed.netloc}{parsed.path}",
            "https://auth.example.com/api/oidc/end-session",
        )
        self.assertEqual(query["client_id"], [OIDC_TEST_SETTINGS["OIDC_RP_CLIENT_ID"]])
        self.assertEqual(
            query["post_logout_redirect_uri"], ["http://testserver/login/"]
        )
        self.assertNotIn("_auth_user_id", self.client.session)


@override_settings(**OIDC_TEST_SETTINGS)
class OIDCApiCoexistenceTestCase(APITestCase):
    fixtures = ["tests.json"]

    def test_api_token_auth_works_when_oidc_enabled(self):
        user = get_user_model().objects.create_user(
            username="oidc-api-user", is_superuser=True
        )
        user.set_unusable_password()
        user.save()
        OIDCIdentity.objects.create(
            user=user, issuer=OIDC_TEST_ISSUER, subject="sub-api"
        )
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.get(reverse("api:child-list"))
        self.assertEqual(response.status_code, 200)
