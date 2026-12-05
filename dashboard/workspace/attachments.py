"""Attachment validation and note persistence use cases."""

from pathlib import Path
import warnings
from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils.translation import gettext as _
from PIL import Image, UnidentifiedImageError
from core.note_attachments import NoteAttachment, delete_stored_file

MAX_FILE_SIZE = 10_000_000
MAX_UPLOADS = 20
MAX_TOTAL_SIZE = 90_000_000
IMAGE_TYPES = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "GIF": "image/gif",
    "WEBP": "image/webp",
}


def validate_uploads(uploads, other_files=()):
    other_files = list(other_files)
    if uploads and not settings.BABY_BUDDY["ALLOW_UPLOADS"]:
        raise PermissionDenied
    if len(uploads) > MAX_UPLOADS:
        raise ValidationError(
            {"attachments": [_("Upload at most 20 files at a time.")]}
        )
    if sum(upload.size for upload in [*uploads, *other_files]) > MAX_TOTAL_SIZE:
        raise ValidationError(
            {
                "attachments": [
                    _("The total upload exceeds 90 MB. Send fewer files at a time.")
                ]
            }
        )
    for upload in [*uploads, *other_files]:
        if not upload.size or upload.size > MAX_FILE_SIZE:
            raise ValidationError(
                {
                    "attachments": [
                        _("Each file must be nonempty and no larger than 10 MB.")
                    ]
                }
            )


def image_type(upload):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(upload) as picture:
                content_type = IMAGE_TYPES.get(
                    picture.format, "application/octet-stream"
                )
                picture.verify()
                return content_type
    except (
        UnidentifiedImageError,
        OSError,
        SyntaxError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        return "application/octet-stream"
    finally:
        upload.seek(0)


def validate_removals(note, ids):
    if ids and (
        note is None or note.attachments.filter(pk__in=ids).count() != len(set(ids))
    ):
        raise ValidationError(
            {"attachments": [_("An attachment does not belong to this note.")]}
        )


def persist(note, uploads, remove_ids):
    created = []
    try:
        for upload in uploads:
            attachment = NoteAttachment(
                note=note,
                original_name=Path(upload.name).name[:255],
                size=upload.size,
                content_type=image_type(upload),
            )
            attachment.file.save(upload.name, upload, save=False)
            from dashboard.offline_operations import track_created_file

            track_created_file(attachment.file)
            created.append(attachment)
            attachment.save()
        note.attachments.filter(pk__in=remove_ids).delete()
    except Exception:
        for attachment in created:
            delete_stored_file(attachment.file.storage, attachment.file.name)
        raise


def output(note):
    return [
        {
            "id": item.pk,
            "name": item.original_name,
            "size": item.size,
            "is_image": item.content_type in IMAGE_TYPES.values(),
            "url": f"/api/v2/notes/{note.pk}/attachments/{item.pk}/",
        }
        for item in note.attachments.all()
    ]
