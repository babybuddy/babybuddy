import base64
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from django.test import SimpleTestCase, override_settings
from django.core.exceptions import ValidationError, PermissionDenied
from notifications import services

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
KEYS = {
    name: base64.urlsafe_b64encode(b"x" * size).decode().rstrip("=")
    for name, size in [("p256dh", 65), ("auth", 16)]
}
ENDPOINT = "https://fcm.googleapis.com/fcm/send/test"


@override_settings(
    WEB_PUSH_PUBLIC_KEY="public",
    WEB_PUSH_PRIVATE_KEY="private",
    WEB_PUSH_SUBJECT="mailto:test@example.com",
)
class PushUnitTests(SimpleTestCase):
    def setUp(self):
        self.user = Mock(pk=1)
        self.user.has_perm.return_value = True
        self.sub = NS(
            pk=1,
            user=self.user,
            active=True,
            session_key="key",
            endpoint=ENDPOINT,
            keys=KEYS,
            language="en",
        )

    def test_validation_configuration(self):
        self.assertTrue(services.configured())
        services.validate_subscription(ENDPOINT, KEYS)
        for endpoint in [
            "http://fcm.googleapis.com/x",
            "https://fcm.googleapis.com:bad/x",
            "https://127.0.0.1/x",
            "https://fcm.googleapis.com.evil.test/x",
            "https://user@fcm.googleapis.com/x",
            "https://fcm.googleapis.com:99/x",
            "https://fcm.googleapis.com/x#y",
        ]:
            with self.assertRaises(ValidationError):
                services.validate_subscription(endpoint, KEYS)
        for keys in [{}, {"p256dh": "x", "auth": "x"}, dict(KEYS, auth="!")]:
            with self.assertRaises(ValidationError):
                services.validate_subscription(ENDPOINT, keys)

    @patch("notifications.services.PushSubscription")
    @patch("notifications.services.require_active")
    def test_registration_and_permission(self, active, model):
        model.objects.update_or_create.return_value = (self.sub, True)
        self.assertIs(
            services.subscribe(self.user, ENDPOINT, KEYS, "session"), self.sub
        )
        self.user.has_perm.return_value = False
        with self.assertRaises(PermissionDenied):
            services.subscribe(self.user, ENDPOINT, KEYS, "session")

    @patch("notifications.services.Session")
    @patch("notifications.services.require_active")
    def test_current_session_and_access_revalidated(self, active, sessions):
        sessions.objects.filter.return_value.first.return_value.get_decoded.return_value = {
            "_auth_user_id": "1"
        }
        self.assertTrue(services.eligible(self.sub))
        sessions.objects.filter.return_value.first.return_value = None
        self.assertFalse(services.eligible(self.sub))
        active.side_effect = PermissionDenied
        self.assertFalse(services.eligible(self.sub))

    @patch("notifications.services.eligible")
    @patch("notifications.services.NotificationDelivery")
    @patch("notifications.services.PushSubscription")
    def test_atomic_outbox_expiration_and_no_channel(self, subs, delivery, eligible):
        activity = NS(pk=3, created_by_id=None, due_at=NOW)
        self.assertEqual(services.enqueue(activity, NOW), "no_channel")
        activity.created_by_id = 1
        self.assertEqual(
            services.enqueue(activity, NOW + timedelta(minutes=16)), "expired"
        )
        subs.objects.filter.return_value.select_related.return_value = [self.sub]
        eligible.return_value = False
        self.assertEqual(services.enqueue(activity, NOW), "no_channel")
        eligible.return_value = True
        self.assertEqual(services.enqueue(activity, NOW), "queued")
        delivery.objects.get_or_create.assert_called_once()

    @patch("requests.Session.post")
    @patch("pywebpush.webpush")
    def test_transport_private_payload_timeout_and_no_redirect(self, webpush, post):
        post.return_value.status_code = 201

        def send(**kwargs):
            self.assertEqual(kwargs["timeout"], 10)
            self.assertNotIn("child", kwargs["data"])
            return kwargs["requests_session"].post(ENDPOINT)

        webpush.side_effect = send
        self.assertEqual(services.send(self.sub, 3, 60), 201)
        self.assertFalse(post.call_args.kwargs["allow_redirects"])

    @patch("notifications.services.send")
    @patch("notifications.services.eligible", return_value=True)
    @patch("notifications.services.PushSubscription")
    @patch("notifications.services.NotificationDelivery")
    def test_dispatch_claim_retry_revocation_expiry_and_failure(
        self, model, subs, eligible, send
    ):
        from requests import Timeout
        from pywebpush import WebPushException

        query = model.objects.filter.return_value.filter.return_value
        query.order_by.return_value.values_list.return_value = [1]
        row = NS(
            subscription=self.sub,
            permission="countdowns.view_countdownactivity",
            payload={},
            activity_id=3,
            attempts=1,
            expires_at=NOW + timedelta(minutes=15),
        )
        model.objects.select_related.return_value.get.return_value = row
        for code, state in [
            (201, "accepted"),
            (410, "revoked"),
            (404, "revoked"),
            (400, "failed"),
            (302, "failed"),
            (429, "pending"),
            (503, "pending"),
        ]:
            send.return_value = code
            services.dispatch(NOW)
            self.assertEqual(
                model.objects.filter.return_value.update.call_args.kwargs["status"],
                state,
            )
        for error in [
            Timeout(),
            ValueError(),
            WebPushException("x"),
            WebPushException("x", response=NS(status_code=410)),
        ]:
            send.side_effect = error
            services.dispatch(NOW)
        send.side_effect = None
        row.attempts = 5
        send.return_value = 503
        services.dispatch(NOW)
        self.assertEqual(
            model.objects.filter.return_value.update.call_args.kwargs["status"],
            "failed",
        )
        row.expires_at = NOW
        services.dispatch(NOW)
        self.assertEqual(
            model.objects.filter.return_value.update.call_args.kwargs["status"],
            "expired",
        )
        row.expires_at = NOW + timedelta(minutes=1)
        eligible.return_value = False
        services.dispatch(NOW)
        self.assertEqual(
            model.objects.filter.return_value.update.call_args.kwargs["status"],
            "revoked",
        )
        query.filter.return_value.update.return_value = 0
        services.dispatch()

    def test_settings_load_push_keys_without_side_effects(self):
        import os
        import runpy

        env = {
            "WEB_PUSH_PUBLIC_KEY": "public",
            "WEB_PUSH_PRIVATE_KEY": "private",
            "WEB_PUSH_SUBJECT": "mailto:test@example.com",
            "DATABASE_URL": "",
            "DB_USER": "test",
            "DB_PASSWORD": "test",
            "DB_HOST": "localhost",
            "DB_PORT": "5432",
            "DB_OPTIONS": "{}",
            "REVERSE_PROXY_AUTH": "True",
            "USE_24_HOUR_TIME_FORMAT": "True",
            "AWS_STORAGE_BUCKET_NAME": "test",
            "EMAIL_HOST": "example.com",
            "SECURE_PROXY_SSL_HEADER": "True",
            "CORS_ALLOWED_ORIGINS": "https://example.com",
        }
        with (
            patch.dict(os.environ, env, clear=True),
            patch("dotenv.load_dotenv"),
            patch("dotenv.find_dotenv", return_value=""),
        ):
            values = runpy.run_module("babybuddy.settings.base")
            self.assertEqual(values["WEB_PUSH_PUBLIC_KEY"], "public")
            self.assertEqual(values["WEB_PUSH_PRIVATE_KEY"], "private")
            with self.assertRaises(ValueError):
                values["strtobool"]("invalid")
            with patch.dict(os.environ, {"DATABASE_URL": "sqlite:///:memory:"}):
                self.assertEqual(
                    runpy.run_module("babybuddy.settings.base")["DATABASES"]["default"][
                        "NAME"
                    ],
                    ":memory:",
                )
