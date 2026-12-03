"""Database, session/CSRF and credential isolation contracts."""

import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import AuthenticationFailed

from api.authentication import TokenAuthentication
from babybuddy.connected_app_models import ConnectedApp
from babybuddy import connected_apps as services


class ConnectedAppsIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("app-owner")
        self.other = get_user_model().objects.create_user("other-owner")
        self.client.force_login(self.user)
        self.base = "/api/v2/connected-apps/"

    def create(self, name="Phone"):
        response = self.client.post(
            self.base, json.dumps({"name": name}), content_type="application/json"
        )
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def test_independent_credentials_and_legacy_survive_rotation(self):
        legacy = Token.objects.create(user=self.user)
        first, second = self.create(), self.create("Tablet")
        adapter = TokenAuthentication()
        for key in (first["key"], second["key"], legacy.key):
            self.assertEqual(adapter.authenticate_credentials(key)[0], self.user)
        app_id = first["app"]["id"]
        response = self.client.post(f"{self.base}{app_id}/replace/")
        self.assertEqual(response.status_code, 200)
        with self.assertRaises(AuthenticationFailed):
            adapter.authenticate_credentials(first["key"])
        self.assertEqual(
            adapter.authenticate_credentials(response.json()["key"])[0], self.user
        )
        self.assertEqual(adapter.authenticate_credentials(second["key"])[0], self.user)
        self.assertEqual(adapter.authenticate_credentials(legacy.key)[0], self.user)
        self.client.post(f"{self.base}{app_id}/revoke/")
        with self.assertRaises(AuthenticationFailed):
            adapter.authenticate_credentials(response.json()["key"])
        self.assertEqual(
            self.client.post(f"{self.base}{app_id}/replace/").status_code, 422
        )
        self.assertEqual(
            self.client.post(f"{self.base}{app_id}/revoke/").status_code, 200
        )

    def test_owner_boundary_and_validation(self):
        item = self.create()
        pk = item["app"]["id"]
        self.assertEqual(
            self.client.post(
                self.base, '{"name":"   "}', content_type="application/json"
            ).status_code,
            422,
        )
        response = self.client.post(
            f"{self.base}{pk}/rename/",
            '{"name":"Renamed"}',
            content_type="application/json",
        )
        self.assertEqual(response.json()["name"], "Renamed")
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.base).json(), [])
        for method, path, data in (
            ("post", f"{pk}/rename/", '{"name":"Stolen"}'),
            ("post", f"{pk}/replace/", "{}"),
            ("post", f"{pk}/revoke/", "{}"),
        ):
            self.assertEqual(
                getattr(self.client, method)(
                    self.base + path, data, content_type="application/json"
                ).status_code,
                404,
            )

    def test_session_csrf_and_token_cannot_manage_connections(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.get(self.base).status_code, 401)
        item = self.create()
        self.assertEqual(
            client.post(
                self.base,
                '{"name":"No"}',
                content_type="application/json",
                HTTP_AUTHORIZATION="Token " + item["key"],
            ).status_code,
            403,
        )
        client.force_login(self.user)
        self.assertEqual(
            client.post(
                self.base, '{"name":"No"}', content_type="application/json"
            ).status_code,
            403,
        )
        csrf = client.get("/api/v2/session/").json()["csrf_token"]
        self.assertEqual(
            client.post(
                self.base,
                '{"name":"Yes"}',
                content_type="application/json",
                HTTP_X_CSRFTOKEN=csrf,
            ).status_code,
            200,
        )
        for suffix in ("replace", "revoke"):
            self.assertEqual(
                client.post(f"{self.base}{item['app']['id']}/{suffix}/").status_code,
                403,
            )
        self.assertEqual(
            client.post(
                f"{self.base}{item['app']['id']}/rename/",
                '{"name":"No"}',
                content_type="application/json",
            ).status_code,
            403,
        )

    def test_digest_storage_listing_and_throttled_usage(self):
        item = self.create()
        app = ConnectedApp.objects.get(pk=item["app"]["id"])
        self.assertNotEqual(app.token_digest, item["key"])
        self.assertEqual(app.token_digest, services.digest(item["key"]))
        before = timezone.now()
        with patch.object(services.timezone, "now", return_value=before):
            services.authenticate(item["key"])
        with patch.object(
            services.timezone, "now", return_value=before + timedelta(minutes=2)
        ):
            services.authenticate(item["key"])
        app.refresh_from_db()
        self.assertEqual(app.last_used_at, before)
        with patch.object(
            services.timezone, "now", return_value=before + timedelta(minutes=6)
        ):
            services.authenticate(item["key"])
        app.refresh_from_db()
        self.assertEqual(app.last_used_at, before + timedelta(minutes=6))
        response = self.client.get(self.base)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertNotIn(item["key"], response.content.decode())
        self.assertNotIn(app.token_digest, response.content.decode())

    def test_inactive_and_expired_accounts_are_refused(self):
        item = self.create()
        self.user.is_active = False
        self.user.save()
        with self.assertRaises(AuthenticationFailed):
            TokenAuthentication().authenticate_credentials(item["key"])
        self.user.is_active = True
        self.user.save()
        self.user.settings.access_expires = timezone.now() - timedelta(days=1)
        self.user.settings.save()
        with self.assertRaises(AuthenticationFailed):
            TokenAuthentication().authenticate_credentials(item["key"])
        self.client.force_login(self.user)
        self.assertIn(self.client.get(self.base).status_code, (401, 403))

    def test_invalid_tokens_and_permissions(self):
        item = self.create()
        self.client.logout()
        response = self.client.get(
            "/api/children/", HTTP_AUTHORIZATION="Token " + item["key"]
        )
        self.assertEqual(response.status_code, 403)
        response = self.client.get(
            "/api/children/", HTTP_AUTHORIZATION="Token " + "x" * 40
        )
        self.assertEqual(response.status_code, 403)
