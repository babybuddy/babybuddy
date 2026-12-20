"""Release administration and selection; HTTP-independent application services."""

import hashlib
import logging
from tempfile import NamedTemporaryFile
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files import File
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from .app_release_models import AppRelease

logger = logging.getLogger(__name__)
PACKAGE = "org.babybuddy.preview.babybuddy_mobile"
MAX_SIZE = 200 * 1024 * 1024


def require_admin(user):
    if not user.is_active or not user.is_staff:
        raise PermissionDenied


def inspect_apk(path):
    # Android verifies the complete signature during installation. Here we read
    # the manifest and signer identity; this is not cryptographic verification.
    from androguard.core.apk import APK
    from loguru import logger as apk_logger

    apk_logger.disable("androguard")
    try:
        apk = APK(path)
        certs = apk.get_certificates_der_v3() or apk.get_certificates_der_v2()
        package = apk.get_package()
        version = int(apk.get_androidversion_code())
        name = apk.get_androidversion_name()
        if (
            package != PACKAGE
            or not 0 < version <= 2100000000
            or not name
            or len(name) > 100
            or len(certs) != 1
        ):
            raise ValueError
        return dict(
            package_name=package,
            version_code=version,
            version_name=name,
            certificate_sha256=hashlib.sha256(certs[0]).hexdigest(),
        )
    except Exception as error:
        raise ValidationError(_("Invalid APK or unsupported application.")) from error


def upload(user, uploaded, notes):
    require_admin(user)
    if not uploaded.name.lower().endswith(".apk") or not 0 < uploaded.size <= MAX_SIZE:
        raise ValidationError(_("Select an APK up to 200 MB."))
    if len(notes) > 10000:
        raise ValidationError(_("Release notes are too long."))
    with NamedTemporaryFile(suffix=".apk") as temporary:
        digest = hashlib.sha256()
        size = 0
        for chunk in uploaded.chunks():
            size += len(chunk)
            if size > MAX_SIZE:
                raise ValidationError(_("Select an APK up to 200 MB."))
            digest.update(chunk)
            temporary.write(chunk)
        temporary.flush()
        metadata = inspect_apk(temporary.name)
        existing = AppRelease.objects.filter(version_code=metadata["version_code"])
        if existing.exists():
            raise ValidationError(_("This version has already been uploaded."))
        release = AppRelease(
            **metadata, notes=notes.strip(), size=size, sha256=digest.hexdigest()
        )
        temporary.seek(0)
        release.file.save("release.apk", File(temporary), save=False)
        try:
            release.save()
        except IntegrityError as error:
            release.file.delete(save=False)
            raise ValidationError(
                _("This version has already been uploaded.")
            ) from error
        except Exception:
            release.file.delete(save=False)
            raise
    logger.info(
        "app_release_uploaded", extra={"release_id": release.pk, "actor_id": user.pk}
    )
    return release


def set_status(user, release_id, status):
    require_admin(user)
    if status not in ("published", "withdrawn"):
        raise ValidationError(_("Invalid release status."))
    # Lock releases in a stable order before evaluating publication history.
    # This serializes publishers of different versions on PostgreSQL too.
    with transaction.atomic():
        list(
            AppRelease.objects.select_for_update()
            .order_by("pk")
            .values_list("pk", flat=True)
        )
        release = AppRelease.objects.select_for_update().get(pk=release_id)
        if status == "published":
            previous = (
                AppRelease.objects.filter(published_at__isnull=False)
                .exclude(pk=release.pk)
                .first()
            )
            # A new signing key starts a separate update stream in latest().
            if previous and previous.version_code >= release.version_code:
                raise ValidationError(_("Publish a newer APK."))
            if release.status != "published":
                release.published_at = timezone.now()
        release.status = status
        release.save(update_fields=["status", "published_at"])
    logger.info(
        "app_release_status_changed",
        extra={"release_id": release.pk, "status": status, "actor_id": user.pk},
    )
    return release


def latest_published():
    """Select a fresh install independently of any installed signing key."""
    return (
        AppRelease.objects.filter(status="published").order_by("-version_code").first()
    )


def latest_version():
    release = latest_published()
    return release.version_name if release else None


def latest(version_code, certificate):
    return AppRelease.objects.filter(
        status="published",
        version_code__gt=version_code,
        certificate_sha256=certificate,
    ).first()
