"""Session-protected upcoming care projection."""

from datetime import datetime
from uuid import UUID
from typing import Literal
from ninja import Router, Schema
from ninja.errors import HttpError
from .offline import idempotent
from django.views.decorators.csrf import csrf_protect
from careplans.administrations import confirm_dose, DoseConflict
from api_v2.workspace import errors
from careplans.queries import upcoming, calendar_month

router = Router(tags=["Calendar"])


class AgendaItem(Schema):
    id: str
    title: str
    child: str
    at: str
    detail: str
    href: str
    end: str | None = None
    treatment_id: int | None = None
    signature: str = ""
    taken_at: str | None = None
    medication_id: int | None = None
    can_confirm: bool = False
    can_skip: bool = False
    status: Literal["pending", "given", "skipped"] = "pending"
    skipped_at: str | None = None
    is_future: bool = False
    as_needed: bool = False
    unscheduled: bool = False


class UpcomingOutput(Schema):
    server_now: str
    until: str
    events: list[AgendaItem]
    doses: list[AgendaItem]


@router.get("/upcoming/", response=UpcomingOutput)
@errors
def upcoming_view(
    request, child_id: int | None = None, dose_days: Literal["1", "3"] = "1"
):
    return upcoming(request.user, child_id, dose_days=int(dose_days))


class CalendarDay(Schema):
    date: str
    in_month: bool
    events: list[AgendaItem]
    doses: list[AgendaItem]


class CalendarOutput(Schema):
    server_now: str
    days: list[CalendarDay]


class ConfirmationInput(Schema):
    scheduled_at: datetime
    expected_signature: str
    request_key: UUID
    time_mode: Literal["now", "explicit"]
    taken_at: str | None = None
    confirm_early: bool = False


class ConfirmationOutput(Schema):
    medication_id: int
    taken_at: str
    recorded_at: str


@router.get("/calendar/", response=CalendarOutput)
@errors
def calendar_view(request, year: int, month: int, child_id: int | None = None):
    return calendar_month(request.user, year, month, child_id)


@router.post("/treatments/{treatment_id}/confirm/", response=ConfirmationOutput)
@csrf_protect
@errors
@idempotent
def confirmation_view(request, treatment_id: int, payload: ConfirmationInput):
    try:
        return confirm_dose(request.user, treatment_id, **payload.model_dump())
    except DoseConflict as error:
        raise HttpError(409, str(error)) from error


class SkipInput(Schema):
    scheduled_at: datetime
    expected_signature: str
    request_key: UUID


class SkipOutput(Schema):
    status: Literal["skipped"]
    recorded_at: str


@router.post("/treatments/{treatment_id}/skip/", response=SkipOutput)
@csrf_protect
@errors
@idempotent
def skip_view(request, treatment_id: int, payload: SkipInput):
    try:
        return confirm_dose(
            request.user,
            treatment_id,
            **payload.model_dump(),
            time_mode="now",
            status="skipped",
        )
    except DoseConflict as error:
        raise HttpError(409, str(error)) from error
