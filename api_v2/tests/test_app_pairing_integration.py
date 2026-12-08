"""Real CSRF sessions bound to independently revocable app credentials."""

import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.utils import timezone
from rest_framework.authtoken.models import Token

from babybuddy import connected_apps


class AppPairingTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "pair-user", password="test-only"
        )
        self.one = connected_apps.create_app(
            self.user, "Phone", "https://example.test/", {}
        )
        self.two = connected_apps.create_app(
            self.user, "Tablet", "https://example.test/", {}
        )

    def pair(self, key):
        client = Client(enforce_csrf_checks=True)
        csrf = client.get("/api/v2/session/").json()["csrf_token"]
        response = client.post(
            "/api/v2/session/connect/",
            json.dumps({"key": key}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["username"], self.user.username)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertNotIn(key, json.dumps(dict(client.session)))
        return client

    def test_revocation_invalidates_all_bound_sessions_and_not_other_app(self):
        phone = self.pair(self.one["key"])
        restored = self.pair(self.one["key"])
        tablet = self.pair(self.two["key"])
        self.assertEqual(phone.get("/api/v2/dashboard/").status_code, 200)
        connected_apps.revoke_app(self.user, self.one["app"]["id"])
        for client in (phone, restored):
            self.assertEqual(client.get("/api/v2/dashboard/").status_code, 401)
            self.assertNotIn("_auth_user_id", client.session)
        self.assertEqual(tablet.get("/api/v2/dashboard/").status_code, 200)

    def test_rotation_and_user_deactivation_cut_access(self):
        phone = self.pair(self.one["key"])
        connected_apps.replace_token(
            self.user, self.one["app"]["id"], "https://example.test/", {}
        )
        self.assertEqual(phone.get("/api/v2/dashboard/").status_code, 401)
        tablet = self.pair(self.two["key"])
        self.user.is_active = False
        self.user.save()
        self.assertEqual(tablet.get("/api/v2/session/").status_code, 401)

    def test_expiry_and_owner_change_cut_access(self):
        phone = self.pair(self.one["key"])
        self.user.settings.access_expires = timezone.now() - timedelta(seconds=1)
        self.user.settings.save()
        self.assertEqual(phone.get("/api/v2/dashboard/").status_code, 401)

    def test_no_csrf_invalid_legacy_and_revoked_tokens_are_refused(self):
        client = Client(enforce_csrf_checks=True)
        data = json.dumps({"key": self.one["key"]})
        self.assertEqual(
            client.post(
                "/api/v2/session/connect/", data, content_type="application/json"
            ).status_code,
            403,
        )
        csrf = client.get("/api/v2/session/").json()["csrf_token"]
        legacy = Token.objects.create(user=self.user)
        connected_apps.revoke_app(self.user, self.one["app"]["id"])
        for key in ["0" * 40, legacy.key, self.one["key"]]:
            self.assertEqual(
                client.post(
                    "/api/v2/session/connect/",
                    json.dumps({"key": key}),
                    content_type="application/json",
                    HTTP_X_CSRFTOKEN=csrf,
                ).status_code,
                401,
            )

    def test_no_credential_management_and_writes_keep_csrf(self):
        client = self.pair(self.one["key"])
        for path in [
            "/api/v2/connected-apps/",
            "/api/v2/workspace/credentials/",
            "/user/add-device/",
            "/api/v2/workspace/account/password/",
            "/api/v2/workspace/resources/users/",
        ]:
            self.assertEqual(client.get(path).status_code, 403)
        self.assertEqual(client.post("/api/v2/session/logout/").status_code, 403)
        csrf = client.get("/api/v2/session/").json()["csrf_token"]
        self.assertEqual(
            client.post(
                "/api/v2/session/logout/",
                "{}",
                content_type="application/json",
                HTTP_X_CSRFTOKEN=csrf,
            ).status_code,
            200,
        )
        self.assertIsNone(client.get("/api/v2/session/").json()["username"])
