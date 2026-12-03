"""Deterministic credential service tests without database access."""

import importlib
import json
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase, RequestFactory
from rest_framework.exceptions import AuthenticationFailed

from babybuddy import connected_apps as service
from babybuddy.connected_app_models import ConnectedApp
from api.authentication import TokenAuthentication
from api_v2 import connected_apps as api


class ConnectedAppsUnitTests(SimpleTestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.user = SimpleNamespace(
            is_active=True, settings=SimpleNamespace(access_expired=False)
        )
        self.app = SimpleNamespace(
            pk=1,
            name="Phone",
            created_at=self.now,
            last_used_at=None,
            revoked_at=None,
            token_digest=service.digest("a" * 40),
            user=self.user,
            save=Mock(),
        )
        self.manager_patch = patch.object(ConnectedApp, "objects")
        self.manager = self.manager_patch.start()
        self.addCleanup(self.manager_patch.stop)
        self.manager.select_for_update.return_value.get.return_value = self.app
        self.manager.select_related.return_value.filter.return_value.first.return_value = (
            self.app
        )
        self.manager.create.return_value = self.app

    def test_new_interface_messages_are_localized(self):
        from django.utils.translation import override
        from dashboard.workspace.i18n import messages

        with override("pt-br"):
            catalog = messages()
            self.assertEqual(catalog["Connected apps"], "Aplicativos conectados")
            self.assertEqual(catalog["Copy token"], "Copiar token")
            self.assertIn(
                "{name}",
                catalog["Revoke access for {name}? This connection will stop working."],
            )

    def test_schema_and_migration(self):
        self.assertEqual(ConnectedApp._meta.get_field("name").max_length, 100)
        migration = importlib.import_module("babybuddy.migrations.0040_connectedapp")
        self.assertEqual(len(migration.Migration.operations), 1)

    def test_name_validation_and_access(self):
        self.assertEqual(service.validate_name(" Phone "), "Phone")
        for name in ("", "   ", "x" * 101):
            with self.assertRaises(ValidationError):
                service.validate_name(name)
        for active, expired in ((False, False), (True, True)):
            self.user.is_active = active
            self.user.settings.access_expired = expired
            with self.assertRaises(PermissionDenied):
                service.require_owner_access(self.user)

    def test_list_contains_only_public_metadata(self):
        self.manager.filter.return_value = [self.app]
        result = service.list_apps(self.user)
        self.manager.filter.assert_called_once_with(user=self.user)
        self.assertEqual(
            set(result[0]), {"id", "name", "created_at", "last_used_at", "revoked_at"}
        )

    @patch.object(service.secrets, "token_hex", return_value="a" * 40)
    def test_create_and_pairing(self, random):
        result = service.create_app.__wrapped__(
            self.user,
            " Phone ",
            "https://example.test/baby/",
            {"ingress_session": "fixture"},
        )
        self.manager.create.assert_called_once_with(
            user=self.user, name="Phone", token_digest=service.digest("a" * 40)
        )
        random.assert_called_once_with(20)
        prefix, payload = result["device"].split(":", 1)
        self.assertEqual(prefix, "BABYBUDDY-LOGIN")
        self.assertEqual(
            json.loads(payload),
            {
                "url": "https://example.test/baby/",
                "api_key": "a" * 40,
                "session_cookies": {"ingress_session": "fixture"},
            },
        )
        self.assertTrue(result["qr"].startswith("data:image/svg+xml"))
        self.assertNotIn(result["key"], result["app"])

    def test_rename_owns_lookup(self):
        result = service.rename_app.__wrapped__(self.user, 1, " Tablet ")
        self.assertEqual(result["name"], "Tablet")
        self.manager.select_for_update.return_value.get.assert_called_once_with(
            pk=1, user=self.user
        )
        self.app.save.assert_called_once_with(update_fields=["name"])

    @patch.object(service.secrets, "token_hex", return_value="b" * 40)
    def test_replace_resets_usage_and_refuses_revoked(self, random):
        self.app.last_used_at = self.now
        result = service.replace_token.__wrapped__(
            self.user, 1, "https://example.test/", {}
        )
        self.assertEqual(result["key"], "b" * 40)
        self.assertEqual(self.app.token_digest, service.digest("b" * 40))
        self.assertIsNone(self.app.last_used_at)
        self.app.revoked_at = self.now
        with self.assertRaises(ValidationError):
            service.replace_token.__wrapped__(self.user, 1, "https://example.test/", {})
        self.assertEqual(random.call_count, 1)

    def test_revoke_is_idempotent(self):
        with patch.object(service.timezone, "now", return_value=self.now):
            result = service.revoke_app.__wrapped__(self.user, 1)
            self.assertEqual(result["revoked_at"], self.now)
            service.revoke_app.__wrapped__(self.user, 1)
        self.app.save.assert_called_once_with(update_fields=["revoked_at"])

    def test_authentication_checks_hash_account_and_revocation(self):
        self.assertIsNone(service.authenticate("short"))
        with patch.object(service.timezone, "now", return_value=self.now):
            self.assertEqual(service.authenticate("a" * 40), (self.user, self.app))
        self.manager.select_related.return_value.filter.assert_called_with(
            token_digest=service.digest("a" * 40)
        )
        self.manager.filter.return_value.update.assert_called_with(
            last_used_at=self.now
        )
        self.app.revoked_at = self.now
        with self.assertRaises(PermissionDenied):
            service.authenticate("a" * 40)
        self.manager.select_related.return_value.filter.return_value.first.return_value = (
            None
        )
        self.assertIsNone(service.authenticate("z" * 40))

    @patch("api.authentication.authenticate")
    @patch("rest_framework.authentication.TokenAuthentication.authenticate_credentials")
    def test_drf_adapter_and_legacy(self, legacy, authenticate):
        adapter = TokenAuthentication()
        authenticate.return_value = (self.user, self.app)
        self.assertEqual(adapter.authenticate_credentials("key"), (self.user, self.app))
        legacy.assert_not_called()
        authenticate.return_value = None
        legacy.return_value = (self.user, "legacy")
        self.assertEqual(adapter.authenticate_credentials("key"), (self.user, "legacy"))
        self.user.settings.access_expired = True
        with self.assertRaises(AuthenticationFailed):
            adapter.authenticate_credentials("key")
        authenticate.side_effect = PermissionDenied
        with self.assertRaises(AuthenticationFailed):
            adapter.authenticate_credentials("key")


class ConnectedAppsTransportUnitTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().post("/api/v2/connected-apps/")
        self.request.user = Mock()
        self.request._dont_enforce_csrf_checks = True

    def test_context_only_includes_ingress_cookie(self):
        self.request.COOKIES = {"sessionid": "private", "ingress_session": "fixture"}
        self.assertEqual(api.pairing_context(self.request), ("http://testserver/", {}))
        self.request.is_homeassistant_ingress_request = True
        self.assertEqual(
            api.pairing_context(self.request)[1], {"ingress_session": "fixture"}
        )
        self.request.COOKIES = {}
        self.assertEqual(api.pairing_context(self.request)[1], {})
        with patch.object(api, "reverse", return_value="/baby/"):
            self.assertEqual(
                api.pairing_context(self.request)[0], "http://testserver/baby/"
            )

    @patch.object(api, "services")
    def test_routes_delegate_and_do_not_cache(self, services):
        services.list_apps.return_value = []
        services.create_app.return_value = {"key": "fixture"}
        services.rename_app.return_value = {"id": 1}
        services.replace_token.return_value = {"key": "replacement"}
        services.revoke_app.return_value = {"id": 1}
        responses = [
            api.index(self.request),
            api.create(self.request, api.NameInput(name="Phone")),
            api.rename(self.request, 1, api.NameInput(name="Tablet")),
            api.replace(self.request, 1),
            api.revoke(self.request, 1),
        ]
        for response in responses:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Cache-Control"], "no-store")
        services.create_app.assert_called_once_with(
            self.request.user, "Phone", "http://testserver/", {}
        )
        services.rename_app.assert_called_once_with(self.request.user, 1, "Tablet")
        services.replace_token.assert_called_once_with(
            self.request.user, 1, "http://testserver/", {}
        )
        services.revoke_app.assert_called_once_with(self.request.user, 1)
