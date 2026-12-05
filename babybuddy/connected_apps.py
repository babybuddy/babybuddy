"""Application services for independent API credentials."""

import hashlib
import json
import secrets
from datetime import timedelta

import segno
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from .connected_app_models import ConnectedApp
from .models import access_expired


def require_owner_access(user):
    if not user.is_active or access_expired(user):
        raise PermissionDenied


def validate_name(name):
    name = name.strip()
    if not name or len(name) > 100:
        raise ValidationError({"name": _("Enter a name with 1 to 100 characters.")})
    return name


def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()


def describe(app):
    return {
        "id": app.pk,
        "name": app.name,
        "created_at": app.created_at,
        "last_used_at": app.last_used_at,
        "revoked_at": app.revoked_at,
    }


def list_apps(user):
    require_owner_access(user)
    return [describe(app) for app in ConnectedApp.objects.filter(user=user)]


def pairing(key, base_url, session_cookies):
    content = "BABYBUDDY-LOGIN:" + json.dumps(
        {"url": base_url, "api_key": key, "session_cookies": session_cookies}
    )
    return {
        "key": key,
        "device": content,
        "qr": segno.make(content, micro=False).svg_data_uri(
            scale=4, light="white", dark="black"
        ),
    }


@transaction.atomic
def create_app(user, name, base_url, session_cookies):
    require_owner_access(user)
    name = validate_name(name)
    key = secrets.token_hex(20)
    app = ConnectedApp.objects.create(user=user, name=name, token_digest=digest(key))
    return {"app": describe(app), **pairing(key, base_url, session_cookies)}


@transaction.atomic
def rename_app(user, app_id, name):
    require_owner_access(user)
    name = validate_name(name)
    app = ConnectedApp.objects.select_for_update().get(pk=app_id, user=user)
    app.name = name
    app.save(update_fields=["name"])
    return describe(app)


@transaction.atomic
def replace_token(user, app_id, base_url, session_cookies):
    require_owner_access(user)
    app = ConnectedApp.objects.select_for_update().get(pk=app_id, user=user)
    if app.revoked_at is not None:
        raise ValidationError(_("This connection has been revoked."))
    key = secrets.token_hex(20)
    app.token_digest = digest(key)
    app.last_used_at = None
    app.save(update_fields=["token_digest", "last_used_at"])
    return {"app": describe(app), **pairing(key, base_url, session_cookies)}


@transaction.atomic
def revoke_app(user, app_id):
    require_owner_access(user)
    app = ConnectedApp.objects.select_for_update().get(pk=app_id, user=user)
    if app.revoked_at is None:
        app.revoked_at = timezone.now()
        app.save(update_fields=["revoked_at"])
    return describe(app)


def authenticate(key):
    """Return a connected credential, or None for the legacy authenticator."""
    if len(key) != 40:
        return None
    app = (
        ConnectedApp.objects.select_related("user", "user__settings")
        .filter(token_digest=digest(key))
        .first()
    )
    if app is None:
        return None
    require_owner_access(app.user)
    if app.revoked_at is not None:
        raise PermissionDenied
    record_usage(app.pk, app.token_digest)
    return app.user, app


def record_usage(app_id, token_digest):
    """Record authentication without a write on every request."""
    now = timezone.now()
    ConnectedApp.objects.filter(
        Q(last_used_at__isnull=True) | Q(last_used_at__lt=now - timedelta(minutes=5)),
        pk=app_id,
        token_digest=token_digest,
        revoked_at__isnull=True,
    ).update(last_used_at=now)
