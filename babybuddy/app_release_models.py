"""Private Android release storage, separate from public media."""

from pathlib import Path
from uuid import uuid4
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models


def release_storage():
    return FileSystemStorage(location=Path(settings.MEDIA_ROOT).parent / "app-releases")


def release_path(instance, filename):
    return f"{uuid4().hex}.apk"


class AppRelease(models.Model):
    file = models.FileField(storage=release_storage, upload_to=release_path)
    package_name = models.CharField(max_length=200)
    version_code = models.PositiveBigIntegerField(unique=True)
    version_name = models.CharField(max_length=100)
    certificate_sha256 = models.CharField(max_length=64)
    sha256 = models.CharField(max_length=64)
    size = models.PositiveBigIntegerField()
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=12,
        default="draft",
        choices=[
            ("draft", "Draft"),
            ("published", "Published"),
            ("withdrawn", "Withdrawn"),
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-version_code"]
