"""Real sessions, ORM transactions and shared invalidation markers."""

from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import transaction
from django.test import TransactionTestCase
from django.utils import timezone
from api_v2.care_events import current_revision
from core.models import Child, DiaperChange, Feeding, Timer
from core.change_models import CareChangeRevision


class CareEventsIntegrationTests(TransactionTestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "sse-test", password="synthetic-only"
        )
        self.client.force_login(self.user)
        self.child = Child.objects.create(
            first_name="Synthetic", last_name="SSE", birth_date=date(2026, 1, 1)
        )

    def test_create_edit_delete_and_rollback(self):
        key = self.client.session.session_key
        before = current_revision(key)
        row = DiaperChange.objects.create(
            child=self.child, time=timezone.now(), wet=True, solid=False
        )
        after = current_revision(key)
        self.assertNotEqual(before, after)
        row.notes = "changed"
        row.save()
        edited = current_revision(key)
        self.assertNotEqual(after, edited)
        row.delete()
        deleted = current_revision(key)
        self.assertNotEqual(edited, deleted)
        try:
            with transaction.atomic():
                DiaperChange.objects.create(
                    child=self.child, time=timezone.now(), wet=True, solid=False
                )
                raise RuntimeError("rollback")
        except RuntimeError:
            pass
        self.assertEqual(current_revision(key), deleted)

    def test_route_reconnect_expiration_and_permissions(self):
        response = self.client.get("/api/v2/care-events/")
        self.assertEqual(response.status_code, 200)
        first = next(iter(response.streaming_content))
        self.assertIn(b"event: change", first)
        response.close()
        digest = current_revision(self.client.session.session_key)
        response = self.client.get("/api/v2/care-events/", HTTP_LAST_EVENT_ID=digest)
        self.assertIn(b"event: ready", next(iter(response.streaming_content)))
        response.close()
        self.client.logout()
        self.assertEqual(self.client.get("/api/v2/care-events/").status_code, 401)
        self.user.is_superuser = False
        self.user.save()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/api/v2/care-events/").status_code, 403)

    def test_only_visible_resources_invalidate_and_session_revokes(self):
        self.user.is_superuser = False
        self.user.save()
        self.user.user_permissions.set(
            Permission.objects.filter(
                codename="view_child", content_type__app_label="core"
            )
        )
        self.client.force_login(self.user)
        key = self.client.session.session_key
        before = current_revision(key)
        DiaperChange.objects.create(
            child=self.child, time=timezone.now(), wet=True, solid=False
        )
        self.assertEqual(before, current_revision(key))
        self.child.first_name = "Renamed"
        self.child.save()
        self.assertNotEqual(before, current_revision(key))
        self.client.logout()
        from django.core.exceptions import PermissionDenied

        with self.assertRaises(PermissionDenied):
            current_revision(key)

    def test_feeding_timer_and_linked_app_revocation(self):
        from datetime import timedelta
        from babybuddy.connected_app_models import ConnectedApp
        from babybuddy.connected_sessions import SESSION_KEY
        from django.core.exceptions import PermissionDenied

        key = self.client.session.session_key
        before = current_revision(key)
        now = timezone.now()
        Feeding.objects.create(
            child=self.child,
            start=now - timedelta(minutes=5),
            end=now,
            type="breast milk",
            method="left breast",
        )
        feeding = current_revision(key)
        self.assertNotEqual(before, feeding)
        timer = Timer.objects.create(child=self.child, user=self.user, name="feedings")
        running = current_revision(key)
        self.assertNotEqual(feeding, running)
        timer.stop()
        self.assertNotEqual(running, current_revision(key))
        app = ConnectedApp.objects.create(
            user=self.user, name="Synthetic", token_digest="a" * 64
        )
        session = self.client.session
        session[SESSION_KEY] = {"id": app.pk, "digest": app.token_digest}
        session.save()
        current_revision(key)
        app.revoked_at = timezone.now()
        app.save()
        with self.assertRaises(PermissionDenied):
            current_revision(key)
