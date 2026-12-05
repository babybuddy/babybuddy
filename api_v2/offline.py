"""Opt-in operation receipts; legacy requests preserve their existing behavior."""

import hashlib
from functools import wraps
from uuid import UUID
from django.http import HttpResponseBase
from django.utils.translation import gettext as _
from ninja import Router, Schema
from ninja.errors import HttpError
from core.offline_models import OfflineOperation
from dashboard.offline_operations import apply_operation, fingerprint, OperationConflict
from dashboard.offline_revisions import RevisionRequired
from dashboard.workspace.catalog import require_active
from django.core.exceptions import PermissionDenied

router = Router(tags=["Offline synchronization"])


def serialized(value):
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if hasattr(value, "chunks"):
        digest = hashlib.sha256()
        for chunk in value.chunks():
            digest.update(chunk)
        value.seek(0)
        return {"name": value.name, "size": value.size, "sha256": digest.hexdigest()}
    if isinstance(value, (list, tuple)):
        return [serialized(item) for item in value]
    if isinstance(value, dict):
        return {key: serialized(item) for key, item in value.items()}
    return value


def check_access(user):
    try:
        require_active(user)
    except PermissionDenied as error:
        raise HttpError(403, _("Permission denied.")) from error


def idempotent(handler):
    @wraps(handler)
    def wrapped(request, *args, **kwargs):
        raw = request.META.get("HTTP_X_OPERATION_KEY")
        if not raw:
            return handler(request, *args, **kwargs)
        try:
            key = UUID(raw)
        except (ValueError, TypeError, AttributeError) as error:
            raise HttpError(400, _("Invalid operation key.")) from error
        if not request.user.is_authenticated or not request.user.is_active:
            raise HttpError(403, _("Permission denied."))
        try:
            require_active(request.user)
        except PermissionDenied as error:
            raise HttpError(403, _("Permission denied.")) from error
        digest = fingerprint(
            {
                "path": request.path,
                "args": serialized(args),
                "kwargs": serialized(kwargs),
                "revision": request.META.get("HTTP_X_BASE_REVISION"),
            }
        )

        def action():
            result = handler(request, *args, **kwargs)
            if isinstance(result, HttpResponseBase):
                # Do not commit writes or retain receipts for failed responses.
                raise HttpError(
                    result.status_code if result.status_code >= 400 else 500,
                    _("The operation could not be completed."),
                )
            return result

        try:
            return apply_operation(request.user, key, digest, action)
        except OperationConflict as error:
            raise HttpError(
                409, _("This operation conflicts with an earlier request.")
            ) from error
        except RevisionRequired as error:
            raise HttpError(
                428, _("Refresh this record before changing it.")
            ) from error

    return wrapped


class Capabilities(Schema):
    version: int


class Receipt(Schema):
    found: bool
    result: dict | None = None


@router.get("/offline/capabilities/", response=Capabilities)
def capabilities(request):
    check_access(request.user)
    return {"version": 1}


@router.get("/offline/operations/{key}/", response=Receipt)
def operation(request, key: UUID):
    check_access(request.user)
    receipt = OfflineOperation.objects.filter(user=request.user, key=key).first()
    return {"found": receipt is not None, "result": receipt.result if receipt else None}
