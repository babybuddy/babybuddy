"""Isolated units for delivery receipts and transport normalization."""

from contextlib import nullcontext
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import JsonResponse
from django.test import SimpleTestCase, RequestFactory
from ninja.errors import HttpError
from api_v2 import offline
from dashboard import offline_operations as service, offline_revisions as revisions


class OperationUnits(SimpleTestCase):
    def setUp(self):
        self.access = patch.object(offline, "require_active").start()
        self.addCleanup(patch.stopall)
        self.user = SimpleNamespace(pk=4, is_active=True, is_authenticated=True)
        self.key = uuid4()

    def test_fingerprint_is_order_independent_and_preserves_content(self):
        self.assertEqual(
            service.fingerprint({"a": 1, "b": 2}), service.fingerprint({"b": 2, "a": 1})
        )
        self.assertNotEqual(
            service.fingerprint({"a": 1}), service.fingerprint({"a": 2})
        )

    @patch.object(service, "OfflineOperation")
    @patch.object(service, "get_user_model")
    @patch.object(service.transaction, "atomic", side_effect=lambda: nullcontext())
    def test_create_replay_and_conflict(self, atomic, user_model, receipts):
        action = Mock(return_value={"at": datetime(2026, 1, 1, tzinfo=timezone.utc)})
        receipts.objects.filter.return_value.first.return_value = None
        result = service.apply_operation(self.user, self.key, "digest", action)
        self.assertEqual(result, {"at": "2026-01-01T00:00:00Z"})
        receipts.objects.create.assert_called_once_with(
            user=self.user, key=self.key, fingerprint="digest", result=result
        )
        user_model.return_value.objects.select_for_update.return_value.get.assert_called_once_with(
            pk=4
        )
        receipts.objects.filter.return_value.first.return_value = SimpleNamespace(
            fingerprint="digest", result=result
        )
        self.assertEqual(
            service.apply_operation(self.user, self.key, "digest", action), result
        )
        action.assert_called_once()
        with self.assertRaises(service.OperationConflict):
            service.apply_operation(self.user, self.key, "other", action)

    def test_inactive_account_never_applies_an_operation(self):
        self.user.is_active = False
        with self.assertRaises(PermissionDenied):
            service.apply_operation(self.user, self.key, "digest", Mock())

    @patch.object(revisions, "resources")
    def test_revision_checks_editable_values_attachments_and_permissions(
        self, resources
    ):
        resources.entry.return_value = {
            "fields": [{"name": "notes", "value": "original"}],
            "attachments": [],
            "active": False,
        }
        expected = revisions.entry_with_revision(self.user, "notes", 5)["revision"]
        revisions.check_revision(self.user, "notes", 5, expected)
        resources.resolve.assert_called_with(self.user, "notes", "change")
        revisions.check_revision(self.user, "notes", 5, expected, delete=True)
        resources.resolve.assert_called_with(self.user, "notes", "delete")
        resources.entry.return_value["fields"][0]["value"] = "other caregiver"
        with self.assertRaises(service.OperationConflict):
            revisions.check_revision(self.user, "notes", 5, expected)
        with self.assertRaises(revisions.RevisionRequired):
            revisions.check_revision(self.user, "notes", 5, None)

    def request(self, key=None):
        request = RequestFactory().post(
            "/api/v2/workspace/resources/changes/",
            HTTP_X_OPERATION_KEY=str(key) if key else "",
        )
        request.user = self.user
        return request

    def test_normalization_hashes_upload_contents_and_rewinds_files(self):
        upload = SimpleUploadedFile("note.txt", b"care note")
        value = offline.serialized(
            {"files": [upload], "schema": offline.Capabilities(version=1)}
        )
        self.assertEqual(value["files"][0]["size"], 9)
        self.assertEqual(len(value["files"][0]["sha256"]), 64)
        self.assertEqual(upload.tell(), 0)
        self.assertEqual(value["schema"], {"version": 1})
        self.assertEqual(offline.serialized(3), 3)

    @patch.object(offline, "apply_operation")
    def test_adapter_opt_in_validation_and_invocation(self, apply):
        handler = Mock(return_value={"id": 7})
        wrapped = offline.idempotent(handler)
        self.assertEqual(wrapped(self.request(), child=7), {"id": 7})
        apply.assert_not_called()
        apply.side_effect = lambda user, key, digest, action: action()
        self.assertEqual(wrapped(self.request(self.key), child=7), {"id": 7})
        self.assertEqual(apply.call_args.args[:2], (self.user, self.key))
        for key, status in [("invalid", 400)]:
            with self.assertRaises(HttpError) as raised:
                wrapped(self.request(key))
            self.assertEqual(raised.exception.status_code, status)
        self.user.is_authenticated = False
        with self.assertRaises(HttpError) as raised:
            wrapped(self.request(self.key))
        self.assertEqual(raised.exception.status_code, 403)

    @patch.object(offline, "apply_operation")
    def test_adapter_does_not_accept_error_responses_or_conflicts(self, apply):
        apply.side_effect = lambda user, key, digest, action: action()
        for status in [422, 200]:
            wrapped = offline.idempotent(
                Mock(return_value=JsonResponse({}, status=status))
            )
            with self.assertRaises(HttpError) as raised:
                wrapped(self.request(self.key))
            self.assertEqual(
                raised.exception.status_code, status if status >= 400 else 500
            )
        wrapped = offline.idempotent(Mock())
        for error, status in [
            (service.OperationConflict(), 409),
            (revisions.RevisionRequired(), 428),
        ]:
            apply.side_effect = error
            with self.assertRaises(HttpError) as raised:
                wrapped(self.request(self.key))
            self.assertEqual(raised.exception.status_code, status)
        self.access.side_effect = PermissionDenied
        with self.assertRaises(HttpError) as raised:
            wrapped(self.request(self.key))
        self.assertEqual(raised.exception.status_code, 403)

    @patch.object(offline, "OfflineOperation")
    def test_capabilities_and_receipt_are_scoped_to_authenticated_user(self, model):
        request = self.request()
        self.assertEqual(offline.capabilities(request), {"version": 1})
        model.objects.filter.return_value.first.return_value = None
        self.assertEqual(
            offline.operation(request, self.key), {"found": False, "result": None}
        )
        model.objects.filter.assert_called_with(user=self.user, key=self.key)
        model.objects.filter.return_value.first.return_value = SimpleNamespace(
            result={"id": 8}
        )
        self.assertEqual(
            offline.operation(request, self.key), {"found": True, "result": {"id": 8}}
        )

    def test_expired_access_cannot_read_capabilities_or_receipts(self):
        self.access.side_effect = PermissionDenied
        for action in [
            lambda: offline.capabilities(self.request()),
            lambda: offline.operation(self.request(), self.key),
        ]:
            with self.assertRaises(HttpError) as raised:
                action()
            self.assertEqual(raised.exception.status_code, 403)

    @patch.object(service, "transaction")
    @patch.object(service, "get_user_model")
    @patch.object(service, "OfflineOperation")
    @patch("core.note_attachments.delete_stored_file")
    def test_failed_receipt_removes_only_files_created_by_this_operation(
        self, remove, model, users, transaction
    ):
        model.objects.filter.return_value.first.return_value = None
        model.objects.create.side_effect = RuntimeError("receipt failed")
        file = SimpleNamespace(storage=Mock(), name="private/attempt.txt")
        service.track_created_file(file)

        def action():
            service.track_created_file(file)
            return {"id": 1}

        with self.assertRaises(RuntimeError):
            service.apply_operation(self.user, self.key, "digest", action)
        remove.assert_called_once_with(file.storage, file.name)
        self.assertIsNone(service._created_files.get())

    @patch("api_v2.diaper_inventory.Child")
    @patch("api_v2.diaper_inventory.services.summary")
    def test_inventory_revision_protects_absolute_stock_and_profile_changes(
        self, summary, child
    ):
        from api_v2 import diaper_inventory as inventory

        data = {
            "current_size": "m",
            "alert_days": 3,
            "sizes": [{"id": "m", "balance": 10}],
        }
        summary.return_value = data
        revision = inventory.inventory(self.request(), 1)["revision"]
        inventory.check_inventory_revision(self.request(), 1)
        request = self.request(self.key)
        with self.assertRaises(revisions.RevisionRequired):
            inventory.check_inventory_revision(request, 1)
        request.META["HTTP_X_BASE_REVISION"] = revision
        inventory.check_inventory_revision(request, 1)
        child.objects.select_for_update.return_value.get.assert_called_with(pk=1)
        data["sizes"][0]["balance"] = 9
        with self.assertRaises(service.OperationConflict):
            inventory.check_inventory_revision(request, 1)
