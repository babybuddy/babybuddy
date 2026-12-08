"""Private note attachment persistence and storage lifecycle."""

from functools import partial
import logging
from pathlib import Path
from uuid import uuid4
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _

logger = logging.getLogger(__name__)


def attachment_storage():
    return FileSystemStorage(
        location=Path(settings.MEDIA_ROOT).parent / "note-attachments"
    )


def attachment_path(instance, filename):
    return uuid4().hex + Path(filename).suffix.lower()[:16]


class NoteAttachment(models.Model):
    note = models.ForeignKey(
        "core.Note", on_delete=models.CASCADE, related_name="attachments"
    )
    file = models.FileField(storage=attachment_storage, upload_to=attachment_path)
    original_name = models.CharField(_("File name"), max_length=255)
    size = models.PositiveBigIntegerField(_("Size"))
    content_type = models.CharField(max_length=100, default="application/octet-stream")

    class Meta:
        ordering = ["pk"]
        verbose_name = _("Note attachment")
        verbose_name_plural = _("Note attachments")
        default_permissions = ()


def delete_stored_file(storage, name):
    try:
        storage.delete(name)
    except OSError:
        logger.exception("attachment_file_cleanup_failed")


@receiver(post_delete, sender=NoteAttachment)
def cleanup_attachment(sender, instance, **kwargs):
    transaction.on_commit(
        partial(delete_stored_file, instance.file.storage, instance.file.name)
    )
