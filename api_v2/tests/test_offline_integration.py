import json
from datetime import date, timedelta
from uuid import uuid4
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.utils import timezone
from core.models import Child, DiaperChange
from core.offline_models import OfflineOperation
from countdowns.models import CountdownPreset, CountdownActivity
from dashboard.offline_operations import apply_operation, fingerprint


class OfflineIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "offline-admin", password="test"
        )
        self.child = Child.objects.create(
            first_name="Offline", birth_date=date(2026, 1, 1)
        )
        self.client.force_login(self.user)
        self.path = "/api/v2/workspace/resources/changes/"
        self.values = {
            "child": self.child.pk,
            "time": (timezone.now() - timedelta(hours=2)).isoformat(),
            "wet": True,
            "solid": False,
            "color": "",
        }

    def save(self, key, values=None, path=None, revision=None):
        headers = {"HTTP_X_OPERATION_KEY": str(key)}
        if revision is not None:
            headers["HTTP_X_BASE_REVISION"] = revision
        return self.client.post(
            path or self.path, {"values": json.dumps(values or self.values)}, **headers
        )

    def test_replay_returns_same_id_and_mutates_once(self):
        key = uuid4()
        first = self.save(key)
        self.assertEqual(first.status_code, 200, first.content)
        repeated = self.save(key)
        self.assertEqual(repeated.json(), first.json())
        self.assertEqual(DiaperChange.objects.count(), 1)
        self.assertEqual(OfflineOperation.objects.count(), 1)
        self.assertEqual(
            DiaperChange.objects.get().time.isoformat(), self.values["time"]
        )
        receipt = self.client.get(f"/api/v2/offline/operations/{key}/")
        self.assertEqual(receipt.json(), {"found": True, "result": first.json()})
        conflict = self.save(key, {**self.values, "notes": "different"})
        self.assertEqual(conflict.status_code, 409, conflict.content)
        self.assertEqual(DiaperChange.objects.count(), 1)

    def test_update_requires_revision_and_rejects_concurrent_changes(self):
        created = self.save(uuid4()).json()
        path = self.path + str(created["id"]) + "/"
        original = self.client.get(path).json()["revision"]
        missing = self.save(uuid4(), {**self.values, "notes": "edit"}, path=path)
        self.assertEqual(missing.status_code, 428, missing.content)
        key = uuid4()
        updated = self.save(
            key, {**self.values, "notes": "edit"}, path=path, revision=original
        )
        self.assertEqual(updated.status_code, 200, updated.content)
        repeated = self.save(
            key, {**self.values, "notes": "edit"}, path=path, revision=original
        )
        self.assertEqual(repeated.status_code, 200, repeated.content)
        stale = self.save(
            uuid4(), {**self.values, "notes": "stale"}, path=path, revision=original
        )
        self.assertEqual(stale.status_code, 409, stale.content)
        self.assertEqual(DiaperChange.objects.get().notes, "edit")

    def test_validation_failure_does_not_create_a_receipt(self):
        response = self.save(uuid4(), {**self.values, "time": "invalid"})
        self.assertEqual(response.status_code, 422, response.content)
        self.assertFalse(OfflineOperation.objects.exists())
        self.assertFalse(DiaperChange.objects.exists())

    def test_receipt_failure_rolls_back_the_domain_mutation(self):
        def action():
            change = DiaperChange.objects.create(
                child=self.child, time=timezone.now(), wet=True, solid=False
            )
            return {"id": change.pk}

        with patch(
            "dashboard.offline_operations.OfflineOperation.objects.create",
            side_effect=RuntimeError("receipt storage failed"),
        ):
            with self.assertRaises(RuntimeError):
                apply_operation(self.user, uuid4(), fingerprint({}), action)
        self.assertFalse(DiaperChange.objects.exists())

    def test_receipts_are_private_and_authentication_is_required(self):
        key = uuid4()
        self.save(key)
        other = get_user_model().objects.create_user("offline-viewer", password="test")
        self.client.force_login(other)
        self.assertFalse(
            self.client.get(f"/api/v2/offline/operations/{key}/").json()["found"]
        )
        forbidden = self.save(uuid4())
        self.assertEqual(forbidden.status_code, 403, forbidden.content)
        self.client.logout()
        self.assertIn(
            self.client.get(f"/api/v2/offline/operations/{key}/").status_code,
            [401, 403],
        )

    def test_replays_do_not_bypass_csrf(self):
        secure = Client(enforce_csrf_checks=True)
        secure.force_login(self.user)
        session = secure.get("/api/v2/session/").json()
        key = uuid4()
        payload = {"values": json.dumps(self.values)}
        first = secure.post(
            self.path,
            payload,
            HTTP_X_OPERATION_KEY=str(key),
            HTTP_X_CSRFTOKEN=session["csrf_token"],
        )
        self.assertEqual(first.status_code, 200, first.content)
        denied = secure.post(self.path, payload, HTTP_X_OPERATION_KEY=str(key))
        self.assertEqual(denied.status_code, 403, denied.content)

    def test_offline_countdown_preserves_original_start_and_deadline(self):
        preset = CountdownPreset.objects.create(
            reason="Care", duration_seconds=300, created_by=self.user
        )
        started = timezone.now() - timedelta(hours=2)
        payload = {
            "preset_id": preset.pk,
            "child_id": self.child.pk,
            "request_id": str(uuid4()),
            "started_at": started.isoformat(),
        }
        response = self.client.post(
            "/api/v2/countdowns/start/",
            json.dumps(payload),
            content_type="application/json",
            HTTP_X_OPERATION_KEY=str(uuid4()),
        )
        self.assertEqual(response.status_code, 200, response.content)
        activity = CountdownActivity.objects.get()
        self.assertEqual(activity.started_at, started)
        self.assertEqual(activity.due_at, started + timedelta(minutes=5))


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from django.db import connection, close_old_connections
from django.test import TransactionTestCase


@skipUnless(
    connection.vendor == "postgresql", "Row-lock concurrency requires PostgreSQL"
)
class OfflineConcurrencyTests(TransactionTestCase):
    def test_two_connections_commit_one_mutation_for_the_same_key(self):
        user = get_user_model().objects.create_superuser(
            "concurrent-offline", password="test"
        )
        child = Child.objects.create(
            first_name="Concurrent", birth_date=date(2026, 1, 1)
        )
        key = uuid4()
        barrier = Barrier(2)

        def deliver():
            close_old_connections()
            try:
                actor = get_user_model().objects.get(pk=user.pk)
                barrier.wait(timeout=10)

                def action():
                    saved = DiaperChange.objects.create(
                        child_id=child.pk, time=timezone.now(), wet=True, solid=False
                    )
                    return {"id": saved.pk}

                return apply_operation(actor, key, "same-request", action)
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: deliver(), range(2)))
        self.assertEqual(results[0], results[1])
        self.assertEqual(DiaperChange.objects.count(), 1)
        self.assertEqual(OfflineOperation.objects.count(), 1)
