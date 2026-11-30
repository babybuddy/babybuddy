"""SQLite integration of consent, session revocation and durable outbox."""

import base64
from datetime import date, timedelta
from uuid import uuid4
from unittest.mock import patch
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.utils import timezone
from core.models import Child
from countdowns import services as countdowns
from notifications import services
from notifications.models import NotificationDelivery, PushSubscription


@override_settings(
    WEB_PUSH_PUBLIC_KEY="public",
    WEB_PUSH_PRIVATE_KEY="private",
    WEB_PUSH_SUBJECT="mailto:test@example.com",
)
class PushIntegrationTests(TestCase):
    def test_outbox_is_unique_and_logout_prevents_delivery(self):
        user = get_user_model().objects.create_superuser("push-test", password="test")
        self.client.force_login(user)
        keys = {
            name: base64.urlsafe_b64encode(b"x" * size).decode().rstrip("=")
            for name, size in [("p256dh", 65), ("auth", 16)]
        }
        sub = services.subscribe(
            user,
            "https://fcm.googleapis.com/fcm/send/test",
            keys,
            self.client.session.session_key,
        )
        self.assertTrue(services.eligible(sub))
        child = Child.objects.create(first_name="QA", birth_date=date(2026, 1, 1))
        preset = countdowns.save_preset(user, "Burping", 1)
        activity = countdowns.start(user, preset.pk, child.pk, uuid4())
        countdowns.finalize(activity.pk, activity.due_at)
        countdowns.finalize(activity.pk, activity.due_at)
        self.assertEqual(NotificationDelivery.objects.count(), 1)
        self.client.logout()
        with patch("notifications.services.send") as send:
            services.dispatch(activity.due_at)
            send.assert_not_called()
        self.assertEqual(NotificationDelivery.objects.get().status, "revoked")

    def test_subscription_api_cannot_revoke_another_account_device(self):
        user = get_user_model().objects.create_superuser("owner", password="test")
        other = get_user_model().objects.create_superuser("other", password="test")
        sub = PushSubscription.objects.create(
            user=user,
            endpoint="https://fcm.googleapis.com/fcm/send/own",
            keys={},
            session_key="session",
        )
        self.client.force_login(other)
        response = self.client.post(
            f"/api/v2/push/subscriptions/{sub.pk}/disable/",
            {},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        sub.refresh_from_db()
        self.assertTrue(sub.active)
