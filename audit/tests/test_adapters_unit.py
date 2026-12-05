"""Authentication and existing service boundaries used by audit capture."""

from types import SimpleNamespace
from unittest.mock import Mock, patch
from django.test import SimpleTestCase, RequestFactory
from django.core.exceptions import PermissionDenied
from rest_framework import authentication
from api.authentication import TokenAuthentication
from babybuddy.connected_app_models import ConnectedApp
from babybuddy import connected_sessions


class AuditAdapterTests(SimpleTestCase):
    def test_drf_request_receives_only_connected_app_identity(self):
        request = SimpleNamespace(_request=SimpleNamespace())
        app = ConnectedApp(pk=3, name="Phone")
        with patch.object(
            authentication.TokenAuthentication, "authenticate"
        ) as authenticate:
            authenticate.return_value = None
            self.assertIsNone(TokenAuthentication().authenticate(request))
            authenticate.return_value = (object(), object())
            TokenAuthentication().authenticate(request)
            self.assertFalse(hasattr(request._request, "audit_app"))
            authenticate.return_value = (object(), app)
            self.assertEqual(TokenAuthentication().authenticate(request)[1], app)
            self.assertIs(request._request.audit_app, app)

    @patch("babybuddy.connected_sessions.login")
    @patch("babybuddy.connected_sessions.connected_apps.authenticate")
    def test_pairing_attribution_precedes_login_and_session_contains_binding(
        self, authenticate, login
    ):
        request = SimpleNamespace(session=Mock())
        app = ConnectedApp(pk=3, name="Phone", token_digest="fixture-hash")
        account = object()
        authenticate.return_value = (account, app)
        request.session = Mock()

        # A mutable session fake retains normal mapping behavior plus flush.
        class Session(dict):
            flush = Mock()

        request.session = Session()

        def logged_in(request, user, backend):
            self.assertIs(request.audit_app, app)

        login.side_effect = logged_in
        connected_sessions.establish(request, "fixture")
        self.assertEqual(request.session["connected_app"]["id"], 3)
        authenticate.return_value = None
        with self.assertRaises(PermissionDenied):
            connected_sessions.establish(request, "fixture")

    @patch("babybuddy.connected_sessions.connected_apps.record_usage")
    @patch("babybuddy.connected_sessions.ConnectedApp.objects")
    @patch(
        "babybuddy.connected_sessions.connected_apps.access_expired", return_value=False
    )
    @patch("babybuddy.connected_sessions.logout")
    def test_bound_session_records_app_and_blocks_audit(
        self, logout, expired, manager, usage
    ):
        request = RequestFactory().get("/api/v2/audit/")
        request.session = {"connected_app": {"id": 3, "digest": "fixture"}}
        request.user = SimpleNamespace(pk=4, is_authenticated=True, is_active=True)
        app = ConnectedApp(pk=3, name="Phone")
        manager.filter.return_value.exists.return_value = True
        manager.get.return_value = app
        downstream = Mock()
        middleware = connected_sessions.ConnectedAppSessionMiddleware(downstream)
        self.assertEqual(middleware(request).status_code, 403)
        self.assertIs(request.audit_app, app)
        downstream.assert_not_called()
        request.path_info = "/api/v2/workspace/"
        middleware(request)
        downstream.assert_called_once_with(request)
        manager.filter.return_value.exists.return_value = False
        response = middleware(request)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response["Cache-Control"], "no-store")
        logout.assert_called_once_with(request)
        request.session = {}
        middleware(request)
        self.assertEqual(downstream.call_count, 2)
