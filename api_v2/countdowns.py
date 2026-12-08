"""Typed session and CSRF protected countdown and device endpoints."""

from datetime import datetime
from typing import Literal
from uuid import UUID
from functools import wraps
from django.conf import settings
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from ninja import Router, Schema
from ninja.errors import HttpError
from .offline import idempotent
from pydantic import Field
from countdowns import services, queries
from countdowns.models import CountdownActivity
from notifications import services as push
from notifications.models import PushSubscription
from dashboard.workspace.catalog import require_active
from .workspace import errors

router = Router(tags=["Countdowns"])


def conflicts(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except services.Conflict as error:
            raise HttpError(409, str(error)) from error

    return wrapped


class PresetInput(Schema):
    reason: str
    minutes: int = Field(ge=1, le=1440)
    active: bool = True
    version: int | None = None


class PresetOutput(PresetInput):
    id: int


class StartInput(Schema):
    preset_id: int
    child_id: int
    request_id: UUID
    started_at: datetime | None = None


class NotesInput(Schema):
    notes: str = Field(max_length=10000)
    version: int


class CancelInput(Schema):
    cancelled_at: datetime | None = None


class ActivityOutput(Schema):
    id: int
    preset_id: int
    child_id: int
    child: str
    reason: str
    duration_seconds: int
    started_at: str
    due_at: str
    ended_at: str | None
    status: Literal["running", "completed", "cancelled"]
    notes: str
    version: int
    owner: str
    elapsed_seconds: int


class CountdownOutput(Schema):
    server_now: str
    items: list[ActivityOutput]
    total: int
    presets: list[PresetOutput]
    can_start: bool
    can_change: bool
    can_create_preset: bool
    can_edit_preset: bool


@router.get("/countdowns/", response=CountdownOutput)
@errors
def countdowns(
    request,
    child_id: int | None = None,
    status: Literal["running", "history", "completed", "cancelled", "all"] = "running",
    page: int = 1,
    since: datetime | None = None,
    until: datetime | None = None,
):
    if (
        page < 1
        or page > 100000
        or any(value and timezone.is_naive(value) for value in (since, until))
        or (since and until and since >= until)
    ):
        raise HttpError(422, "Invalid date range or page")
    return queries.listing(request.user, child_id, status, page, since, until)


@router.post("/countdown-presets/", response=PresetOutput)
@csrf_protect
@errors
@idempotent
def create_preset(request, payload: PresetInput):
    return queries.preset_data(
        services.save_preset(request.user, **payload.model_dump())
    )


@router.post("/countdown-presets/{pk}/", response=PresetOutput)
@csrf_protect
@errors
@conflicts
@idempotent
def edit_preset(request, pk: int, payload: PresetInput):
    return queries.preset_data(
        services.save_preset(request.user, pk=pk, **payload.model_dump())
    )


@router.post("/countdowns/start/", response=ActivityOutput)
@csrf_protect
@errors
@conflicts
@idempotent
def start(request, payload: StartInput):
    return queries.activity_data(services.start(request.user, **payload.model_dump()))


@router.get("/countdowns/{pk}/", response=ActivityOutput)
@errors
def detail(request, pk: int):
    services.authorize(request.user, "view_countdownactivity")
    return queries.activity_data(
        CountdownActivity.objects.select_related("child", "created_by").get(pk=pk)
    )


@router.post("/countdowns/{pk}/cancel/", response=ActivityOutput)
@csrf_protect
@errors
@conflicts
@idempotent
def cancel(request, pk: int, payload: CancelInput | None = None):
    return queries.activity_data(
        services.cancel(
            request.user, pk, cancelled_at=payload.cancelled_at if payload else None
        )
    )


@router.post("/countdowns/{pk}/notes/", response=ActivityOutput)
@csrf_protect
@errors
@conflicts
@idempotent
def notes(request, pk: int, payload: NotesInput):
    return queries.activity_data(
        services.save_notes(request.user, pk, **payload.model_dump())
    )


class PushKeys(Schema):
    p256dh: str = Field(max_length=100)
    auth: str = Field(max_length=30)


class SubscriptionInput(Schema):
    endpoint: str = Field(max_length=2048)
    keys: PushKeys


class DeviceOutput(Schema):
    id: int
    active: bool


class PushOutput(Schema):
    public_key: str
    configured: bool
    devices: list[DeviceOutput]


@router.get("/push/", response=PushOutput)
@errors
def devices(request):
    require_active(request.user)
    return {
        "public_key": settings.WEB_PUSH_PUBLIC_KEY,
        "configured": push.configured(),
        "devices": list(
            PushSubscription.objects.filter(user=request.user).values("id", "active")
        ),
    }


@router.post("/push/subscriptions/", response=DeviceOutput)
@csrf_protect
@errors
def subscribe(request, payload: SubscriptionInput):
    sub = push.subscribe(
        request.user,
        payload.endpoint,
        payload.keys.model_dump(),
        request.session.session_key,
    )
    return {"id": sub.pk, "active": sub.active}


@router.post("/push/subscriptions/{pk}/disable/", response=DeviceOutput)
@csrf_protect
@errors
def unsubscribe(request, pk: int):
    require_active(request.user)
    sub = PushSubscription.objects.get(pk=pk, user=request.user)
    sub.active = False
    sub.save(update_fields=["active"])
    return {"id": sub.pk, "active": False}
