"""Real note uploads, authorization, download and transaction contracts."""

from datetime import date
from io import BytesIO
import json
import tempfile
from pathlib import Path
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from core.models import Child, Note
from core.note_attachments import NoteAttachment, attachment_storage


class NoteAttachmentsIntegrationTests(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.storage = attachment_storage()
        self.old_storage = NoteAttachment._meta.get_field("file").storage
        self.storage.location = str(Path(self.temp.name) / "private")
        NoteAttachment._meta.get_field("file").storage = self.storage
        self.addCleanup(
            setattr, NoteAttachment._meta.get_field("file"), "storage", self.old_storage
        )
        self.user = get_user_model().objects.create_superuser(
            "attachments", password="test"
        )
        self.client.force_login(self.user)
        self.child = Child.objects.create(
            first_name="Baby", birth_date=date(2026, 1, 1)
        )
        self.base = "/api/v2/workspace/resources/notes/"
        self.values = {
            "child": self.child.pk,
            "note": "Visit",
            "time": "2026-11-30T10:00:00",
            "tags": "",
        }

    def upload(self, pk=None, **extra):
        return self.client.post(
            self.base + (f"{pk}/" if pk else ""),
            {"values": json.dumps(self.values), **extra},
        )

    def test_upload_preview_download_removal_and_existing_photo(self):
        photo = BytesIO()
        Image.new("RGB", (2, 2)).save(photo, "PNG")
        response = self.upload(
            attachments=[
                SimpleUploadedFile("photo.png", photo.getvalue()),
                SimpleUploadedFile("report.pdf", b"PDF test"),
            ]
        )
        self.assertEqual(response.status_code, 200, response.content)
        note = Note.objects.get(pk=response.json()["id"])
        note.image.name = "notes/images/existing.png"
        note.save()
        detail = self.client.get(self.base + f"{note.pk}/").json()
        self.assertEqual(len(detail["attachments"]), 2)
        image, document = detail["attachments"]
        self.assertTrue(image["is_image"])
        self.assertFalse(document["is_image"])
        response = self.client.get(image["url"] + "?preview=true")
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertIn("inline", response["Content-Disposition"])
        response.close()
        response = self.client.get(document["url"] + "?preview=true")
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(b"".join(response.streaming_content), b"PDF test")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertTrue(Path(self.storage.location).exists())
        stored = NoteAttachment.objects.get(pk=document["id"]).file.path
        with self.captureOnCommitCallbacks(execute=True):
            response = self.upload(note.pk, remove_attachments=[document["id"]])
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(Path(stored).exists())
        note.refresh_from_db()
        self.assertEqual(note.image.name, "notes/images/existing.png")
        self.assertEqual(note.attachments.count(), 1)
        with self.captureOnCommitCallbacks(execute=True):
            note.delete()
        self.assertEqual(NoteAttachment.objects.count(), 0)

    def test_invalid_upload_is_atomic_and_foreign_removal_is_rejected(self):
        response = self.upload(attachments=SimpleUploadedFile("empty.txt", b""))
        self.assertEqual(response.status_code, 422)
        self.assertEqual(Note.objects.count(), 0)
        note = Note.objects.create(child=self.child, note="Existing")
        response = self.upload(note.pk, remove_attachments=[999])
        self.assertEqual(response.status_code, 422)
        note.refresh_from_db()
        self.assertEqual(note.note, "Existing")
        with override_settings(BABY_BUDDY={"ALLOW_UPLOADS": False}):
            self.assertEqual(
                self.upload(
                    attachments=SimpleUploadedFile("a.txt", b"data")
                ).status_code,
                403,
            )

    def test_download_requires_view_note_and_correct_parent(self):
        response = self.upload(
            attachments=SimpleUploadedFile("a.html", b"<script>test</script>")
        )
        note = Note.objects.get(pk=response.json()["id"])
        url = self.client.get(self.base + f"{note.pk}/").json()["attachments"][0]["url"]
        self.assertEqual(
            self.client.get(url.replace(f"notes/{note.pk}/", "notes/999/")).status_code,
            404,
        )
        self.client.force_login(get_user_model().objects.create_user("unauthorized"))
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(
            self.upload(attachments=SimpleUploadedFile("a.txt", b"x")).status_code, 403
        )
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 401)
