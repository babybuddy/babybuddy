"""Read-only SSE invalidations. Existing authenticated REST remains authoritative."""

import hashlib
import json
import threading
import time
from importlib import import_module
from types import SimpleNamespace

from django.conf import settings
from django.contrib.auth import get_user
from django.core.exceptions import PermissionDenied
from django.db import close_old_connections
from django.http import StreamingHttpResponse
from django.utils.translation import gettext as _
from ninja import Router
from ninja.errors import HttpError

from babybuddy.connected_app_models import ConnectedApp
from babybuddy.connected_sessions import SESSION_KEY
from core.care_changes import RESOURCES
from core.change_models import CareChangeRevision
from dashboard.read_model import require_access

router = Router(tags=["Care events"])
# Release Gunicorn has four threads per worker. Reserve at least two for REST.
_slots = threading.BoundedSemaphore(2)


def current_revision(session_key):
    session = import_module(settings.SESSION_ENGINE).SessionStore(
        session_key=session_key
    )
    user = get_user(SimpleNamespace(session=session))
    if not user.is_authenticated:
        raise PermissionDenied
    require_access(user)
    binding = session.get(SESSION_KEY)
    if binding is not None and (
        not isinstance(binding, dict)
        or not ConnectedApp.objects.filter(
            pk=binding.get("id"),
            user_id=user.pk,
            token_digest=binding.get("digest"),
            revoked_at__isnull=True,
        ).exists()
    ):
        raise PermissionDenied
    allowed = tuple(r for r in RESOURCES if user.has_perm(f"core.view_{r}"))
    rows = list(
        CareChangeRevision.objects.filter(resource__in=allowed)
        .order_by("resource")
        .values_list("resource", "revision")
    )
    # Include permissions so revocations invalidate previously displayed records.
    return hashlib.sha256(repr((allowed, rows)).encode()).hexdigest()


def frame(event, revision=None):
    prefix = f"id: {revision}\n" if revision is not None else ""
    return f'{prefix}event: {event}\ndata: {json.dumps({"changed": event == "change"})}\n\n'


def stream(session_key, previous, *, read=current_revision, sleep=time.sleep, ticks=10):
    # A short lease revalidates auth and prevents indefinite WSGI occupancy.
    try:
        for index in range(ticks):
            close_old_connections()
            try:
                revision = read(session_key)
            except PermissionDenied:
                yield frame("auth-expired")
                return
            if revision != previous:
                yield frame("change", revision)
            elif index == 0:
                yield frame("ready", revision)
            else:
                yield ": heartbeat\n\n"
            previous = revision
            sleep(2)
    finally:
        close_old_connections()


@router.get("/care-events/", response=None)
def events(request):
    try:
        require_access(request.user)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    if not _slots.acquire(blocking=False):
        raise HttpError(429, _("Too many event streams."))
    try:
        response = StreamingHttpResponse(
            stream(
                request.session.session_key, request.headers.get("Last-Event-ID", "")
            ),
            content_type="text/event-stream",
        )
        # Response.close also runs when the iterator was never consumed.
        response._resource_closers.append(_slots.release)
        response["Cache-Control"] = "no-store, no-transform"
        response["X-Accel-Buffering"] = "no"
        return response
    except Exception:
        _slots.release()
        raise
