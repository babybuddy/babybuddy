from datetime import date, timedelta
from uuid import uuid4
from unittest.mock import patch
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.utils import timezone
from countdowns.models import CountdownPreset, CountdownActivity
from countdowns import services
from core.models import Child


class CountdownIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "countdown-test", password="test"
        )
        self.child = Child.objects.create(
            first_name="Test", birth_date=date(2026, 1, 1)
        )
        self.preset = services.save_preset(self.user, "Burping", 20)
        self.client.force_login(self.user)

    def test_snapshot_retry_completion_and_notes(self):
        key = uuid4()
        activity = services.start(self.user, self.preset.pk, self.child.pk, key)
        self.assertEqual(
            activity.pk,
            services.start(self.user, self.preset.pk, self.child.pk, key).pk,
        )
        services.save_preset(self.user, "Changed", 15, False, self.preset.pk, 1)
        activity.refresh_from_db()
        self.assertEqual(activity.reason, "Burping")
        self.assertEqual(activity.duration_seconds, 1200)
        services.finalize(activity.pk, activity.due_at + timedelta(seconds=30))
        activity.refresh_from_db()
        self.assertEqual(activity.ended_at, activity.due_at)
        self.assertEqual(activity.notification_status, "no_channel")
        with self.assertRaises(services.Conflict):
            services.cancel(self.user, activity.pk)
        services.save_notes(self.user, activity.pk, "Burped", activity.version)
        with self.assertRaises(services.Conflict):
            services.save_notes(self.user, activity.pk, "Stale", activity.version)
        self.assertEqual(CountdownActivity.objects.count(), 1)

    def test_cancel_and_transaction_rollback(self):
        activity = services.start(self.user, self.preset.pk, self.child.pk, uuid4())
        services.cancel(self.user, activity.pk)
        services.cancel(self.user, activity.pk)
        activity.refresh_from_db()
        self.assertEqual(activity.status, "cancelled")
        services.finalize(activity.pk, activity.due_at)
        activity.refresh_from_db()
        self.assertEqual(activity.status, "cancelled")
        other = services.start(self.user, self.preset.pk, self.child.pk, uuid4())
        with patch("notifications.services.enqueue", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                services.finalize(other.pk, other.due_at)
        other.refresh_from_db()
        self.assertEqual(other.status, "running")

    def test_api_schema_permissions_csrf_and_boundaries(self):
        response = self.client.get("/api/v2/countdowns/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/v2/countdowns/?page=0").status_code, 422)
        self.assertEqual(
            self.client.get(
                "/api/v2/countdowns/?since=2026-01-01T00:00:00"
            ).status_code,
            422,
        )
        payload = {
            "preset_id": self.preset.pk,
            "child_id": self.child.pk,
            "request_id": str(uuid4()),
        }
        response = self.client.post(
            "/api/v2/countdowns/start/", payload, content_type="application/json"
        )
        self.assertEqual(response.status_code, 200, response.content)
        pk = response.json()["id"]
        self.assertEqual(self.client.get(f"/api/v2/countdowns/{pk}/").status_code, 200)
        self.assertEqual(
            self.client.post(
                f"/api/v2/countdowns/{pk}/cancel/", {}, content_type="application/json"
            ).status_code,
            200,
        )
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(
            csrf.post(
                "/api/v2/countdowns/start/", payload, content_type="application/json"
            ).status_code,
            403,
        )
        self.client.logout()
        self.assertEqual(self.client.get("/api/v2/countdowns/").status_code, 401)
