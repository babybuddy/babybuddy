"""Deterministic attachment rules, storage lifecycle and delivery tests."""

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock, patch
from django.core.exceptions import ValidationError, PermissionDenied
from django.http import Http404
from django.test import SimpleTestCase, override_settings
from PIL import Image
from core import note_attachments as model
from dashboard.workspace import attachments as service
from api_v2 import note_attachments as api


class NoteAttachmentUnitTests(SimpleTestCase):
    def test_upload_limits_and_disabled_uploads(self):
        service.validate_uploads([SimpleNamespace(size=1)])
        for uploads in (
            [Mock()] * 21,
            [SimpleNamespace(size=0)],
            [SimpleNamespace(size=service.MAX_FILE_SIZE + 1)],
        ):
            with self.assertRaises(ValidationError):
                service.validate_uploads(uploads)
        with override_settings(BABY_BUDDY={"ALLOW_UPLOADS": False}):
            service.validate_uploads([])
            with self.assertRaises(PermissionDenied):
                service.validate_uploads([Mock()])

    def test_total_upload_limit_includes_legacy_photo(self):
        files = [SimpleNamespace(size=10_000_000)] * 9
        service.validate_uploads(files)
        with self.assertRaisesMessage(ValidationError, "10 MB"):
            service.validate_uploads([], [SimpleNamespace(size=10_000_001)])
        with self.assertRaisesMessage(ValidationError, "90 MB"):
            service.validate_uploads(files, [SimpleNamespace(size=1)])
        with self.assertRaisesMessage(ValidationError, "90 MB"):
            service.validate_uploads([SimpleNamespace(size=10_000_000)] * 10)

    def test_identifies_verified_images_and_rewinds_all_files(self):
        image = BytesIO()
        Image.new("RGB", (1, 1)).save(image, "PNG")
        image.seek(0)
        self.assertEqual(service.image_type(image), "image/png")
        self.assertEqual(image.tell(), 0)
        data = BytesIO(b"arbitrary document")
        self.assertEqual(service.image_type(data), "application/octet-stream")
        self.assertEqual(data.tell(), 0)

    def test_removal_scope_and_metadata(self):
        note = Mock(pk=7)
        note.attachments.filter.return_value.count.return_value = 1
        service.validate_removals(note, [1, 1])
        for instance, ids in ((None, [1]), (note, [1, 2])):
            with self.assertRaises(ValidationError):
                service.validate_removals(instance, ids)
        service.validate_removals(None, [])
        note.attachments.all.return_value = [
            SimpleNamespace(
                pk=1, original_name="a.png", size=4, content_type="image/png"
            )
        ]
        result = service.output(note)[0]
        self.assertTrue(result["is_image"])
        self.assertEqual(result["url"], "/api/v2/notes/7/attachments/1/")

    @patch.object(service, "NoteAttachment")
    @patch.object(service, "image_type", return_value="application/octet-stream")
    def test_storage_save_and_cleanup_when_database_fails(self, mime, attachment):
        note = Mock()
        upload = Mock(size=8)
        upload.name = "document.pdf"
        service.persist(note, [upload], [3])
        attachment.return_value.file.save.assert_called_once_with(
            "document.pdf", upload, save=False
        )
        note.attachments.filter.assert_called_with(pk__in=[3])
        attachment.return_value.save.side_effect = RuntimeError("database failed")
        with (
            patch.object(service, "delete_stored_file") as cleanup,
            self.assertRaises(RuntimeError),
        ):
            service.persist(note, [upload], [])
        cleanup.assert_called_once()

    @override_settings(MEDIA_ROOT="/config/media")
    def test_private_storage_random_paths_and_deferred_cleanup(self):
        self.assertEqual(
            model.attachment_storage().location, "/config/note-attachments"
        )
        with patch.object(model, "uuid4", return_value=SimpleNamespace(hex="random")):
            self.assertEqual(model.attachment_path(None, "../Photo.PNG"), "random.png")
        storage = Mock()
        model.delete_stored_file(storage, "name")
        storage.delete.assert_called_once_with("name")
        storage.delete.side_effect = OSError
        with patch.object(model.logger, "exception") as log:
            model.delete_stored_file(storage, "name")
            log.assert_called_once()
        instance = Mock()
        instance.file.name = "stored"
        with patch.object(model.transaction, "on_commit") as commit:
            model.cleanup_attachment(None, instance)
        commit.call_args.args[0]()
        instance.file.storage.delete.assert_called_once_with("stored")

    @patch.object(api, "resolve")
    @patch.object(api.NoteAttachment.objects, "get")
    def test_download_headers_missing_file_and_image_preview(self, get, resolve):
        item = Mock(original_name="test.html", content_type="text/html")
        item.file.open.return_value = BytesIO(b"safe download")
        get.return_value = item
        response = api.download(Mock(), 1, 2, preview=True)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Cache-Control"], "private, no-store")
        response.close()
        item.content_type = "image/png"
        item.file.open.return_value = BytesIO(b"image")
        response = api.download(Mock(), 1, 2, preview=True)
        self.assertIn("inline", response["Content-Disposition"])
        response.close()
        item.file.open.side_effect = FileNotFoundError
        with self.assertRaises(Http404):
            api.download(Mock(), 1, 2)


class NoteAttachmentOrchestrationTests(SimpleTestCase):
    def test_note_save_delegates_attachments_and_rejects_other_resources(self):
        from dashboard.workspace import resources

        form = Mock(fields={})
        form.is_valid.return_value = True
        saved = form.save.return_value
        saved.pk = 7
        upload = SimpleNamespace(size=1)
        with (
            patch.object(resources, "resolve"),
            patch.object(resources, "build_form", return_value=form),
            patch.object(resources.attachments, "persist") as persist,
        ):
            result = resources.save_entry.__wrapped__(
                Mock(), "notes", {}, uploads=[upload]
            )
            self.assertEqual(result, {"id": 7, "kind": "notes"})
            persist.assert_called_once_with(saved, [upload], [])
            with self.assertRaises(ValidationError):
                resources.save_entry.__wrapped__(Mock(), "weight", {}, uploads=[upload])

    def test_note_entry_includes_attachment_metadata(self):
        from dashboard.workspace import resources

        resource = Mock()
        resource.model._meta.fields = []
        with (
            patch.object(resources, "resolve", return_value=resource),
            patch.object(resources, "build_form"),
            patch.object(resources, "project_form", return_value=[]),
            patch.object(resources, "allowed", return_value=True),
            patch.object(
                resources.attachments, "output", return_value=[{"id": 1}]
            ) as output,
        ):
            result = resources.entry(Mock(), "notes", 7)
            self.assertEqual(result["attachments"], [{"id": 1}])
            output.assert_called_once_with(resource.model.objects.get.return_value)
