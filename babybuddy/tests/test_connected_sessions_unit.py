"""App session binding and transport without database access."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.core.exceptions import PermissionDenied
from django.test import SimpleTestCase, RequestFactory
from ninja.errors import HttpError

from babybuddy import connected_sessions as service
from api_v2 import app_pairing


class ConnectedSessionTests(SimpleTestCase):
    def setUp(self):
        self.user = SimpleNamespace(pk=1, is_authenticated=True, is_active=True)
        self.request = SimpleNamespace(
            user=self.user, session={}, path_info="/api/v2/dashboard/"
        )
        self.response = Mock()
        self.middleware = service.ConnectedAppSessionMiddleware(self.response)
        usage_patch = patch.object(service.connected_apps, "record_usage")
        self.usage = usage_patch.start()
        self.addCleanup(usage_patch.stop)

    @patch.object(service, "login")
    @patch.object(service.connected_apps, "authenticate")
    def test_establish_binds_only_digest_after_login(self, authenticate, login):
        self.request.session = Mock()
        self.request.session.__setitem__ = Mock()
        app = SimpleNamespace(pk=8, token_digest="digest")
        authenticate.return_value = (self.user, app)
        service.establish(self.request, "secret")
        self.request.session.flush.assert_called_once()
        login.assert_called_once_with(
            self.request, self.user, backend="django.contrib.auth.backends.ModelBackend"
        )
        self.request.session.__setitem__.assert_called_once_with(
            service.SESSION_KEY, {"id": 8, "digest": "digest"}
        )
        authenticate.return_value = None
        with self.assertRaises(PermissionDenied):
            service.establish(self.request, "wrong")

    def test_browser_sessions_pass_unchanged(self):
        self.assertEqual(self.middleware(self.request), self.response.return_value)
        self.response.assert_called_once_with(self.request)

    @patch.object(service.connected_apps, "access_expired", return_value=False)
    @patch.object(service.ConnectedApp, "objects")
    @patch.object(service, "logout")
    def test_bound_sessions_require_active_owned_current_credential(
        self, logout, model, expired
    ):
        self.request.session[service.SESSION_KEY] = {"id": 8, "digest": "digest"}
        model.filter.return_value.exists.return_value = True
        self.assertEqual(self.middleware(self.request), self.response.return_value)
        model.filter.assert_called_with(
            pk=8, user_id=1, token_digest="digest", revoked_at__isnull=True
        )
        self.usage.assert_called_once_with(8, "digest")
        self.request.path_info = "/media/photo.png"
        self.assertEqual(self.middleware(self.request), self.response.return_value)
        for path in [
            "/admin/",
            "/user/add-device/",
            "/api/v2/connected-apps/",
            "/api/v2/workspace/credentials/",
            "/api/v2/workspace/account/password/",
            "/api/v2/workspace/resources/users/1/",
            "/api/v2/workspace/forms/users/",
            "/api/v2/workspace/users/1/unlock/",
            "/api/v2/workspace/password-reset/",
            "/api/v2/session/login/",
        ]:
            self.request.path_info = path
            self.assertEqual(self.middleware(self.request).status_code, 403)
        model.filter.return_value.exists.return_value = False
        response = self.middleware(self.request)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response["Cache-Control"], "no-store")
        logout.assert_called_once_with(self.request)
        expired.return_value = True
        self.assertEqual(self.middleware(self.request).status_code, 401)
        self.user.is_active = False
        self.assertEqual(self.middleware(self.request).status_code, 401)
        self.user.is_authenticated = False
        self.assertEqual(self.middleware(self.request).status_code, 401)

    @patch.object(app_pairing, "establish")
    @patch.object(app_pairing, "session", return_value={"username": "tester"})
    def test_pair_route_returns_session_without_secret(self, session, establish):
        request = RequestFactory().post("/api/v2/session/connect/")
        request._dont_enforce_csrf_checks = True
        response = app_pairing.connect(request, app_pairing.PairInput(key="secret"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertNotIn(b"secret", response.content)
        establish.assert_called_once_with(request, "secret")
        establish.side_effect = PermissionDenied
        with self.assertRaises(HttpError) as error:
            app_pairing.connect(request, app_pairing.PairInput(key="bad"))
        self.assertEqual(error.exception.status_code, 401)
