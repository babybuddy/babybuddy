"""Apply a mutation and persist its replay result in the same transaction."""

from contextvars import ContextVar
import hashlib
import json
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from core.offline_models import OfflineOperation

_created_files = ContextVar("offline_created_files", default=None)


def track_created_file(file):
    files = _created_files.get()
    if files is not None:
        files.append((file.storage, file.name))


class OperationConflict(Exception):
    pass


def fingerprint(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), cls=DjangoJSONEncoder
        ).encode()
    ).hexdigest()


def apply_operation(user, key, digest, action):
    if not user.is_active:
        raise PermissionDenied
    from core.note_attachments import delete_stored_file

    files = []
    token = _created_files.set(files)
    try:
        with transaction.atomic():
            # Serialize concurrent retries, including the first request for a key.
            get_user_model().objects.select_for_update().get(pk=user.pk)
            receipt = OfflineOperation.objects.filter(user=user, key=key).first()
            if receipt is not None:
                if receipt.fingerprint != digest:
                    raise OperationConflict("The operation key has different contents.")
                return receipt.result
            result = action()
            # Normalize dates/decimals before JSONField storage and replay.
            result = json.loads(json.dumps(result, cls=DjangoJSONEncoder))
            OfflineOperation.objects.create(
                user=user, key=key, fingerprint=digest, result=result
            )
            return result
    except Exception:
        # Storage is outside the DB transaction; remove only this failed attempt's files.
        for storage, name in files:
            delete_stored_file(storage, name)
        raise
    finally:
        _created_files.reset(token)
