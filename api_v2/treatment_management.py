"""Authenticated treatment controls without changing the legacy medication API."""

from typing import Literal
from uuid import UUID
from ninja import Router, Schema
from ninja.errors import HttpError
from .offline import idempotent
from django.views.decorators.csrf import csrf_protect
from api_v2.workspace import errors
from api_v2.upcoming import ConfirmationOutput
from careplans import treatment_management as service
from careplans.administrations import DoseConflict

router = Router(tags=["Treatments"])


class TreatmentOutput(Schema):
    id: int
    child_id: int
    name: str
    detail: str
    mode: Literal["scheduled", "when_needed", "manual"]
    active: bool
    start: str
    end: str | None
    interval_minutes: int | None
    daily_times: str
    signature: str
    can_change: bool
    can_record: bool


class TreatmentList(Schema):
    can_add: bool
    items: list[TreatmentOutput]


class ActivationInput(Schema):
    active: bool
    expected_signature: str


class RecordInput(Schema):
    expected_signature: str
    request_key: UUID
    time_mode: Literal["now", "explicit"]
    taken_at: str | None = None


def invoke(action, *args, **kwargs):
    try:
        return action(*args, **kwargs)
    except DoseConflict as error:
        raise HttpError(409, str(error)) from error


@router.get("/treatments/", response=TreatmentList)
@errors
def list_view(request, child_id: int | None = None):
    return service.treatments(request.user, child_id)


@router.post("/treatments/{treatment_id}/activation/", response=TreatmentOutput)
@csrf_protect
@errors
@idempotent
def activation_view(request, treatment_id: int, payload: ActivationInput):
    return invoke(service.activate, request.user, treatment_id, **payload.model_dump())


@router.post("/treatments/{treatment_id}/record/", response=ConfirmationOutput)
@csrf_protect
@errors
@idempotent
def record_view(request, treatment_id: int, payload: RecordInput):
    return invoke(service.record, request.user, treatment_id, **payload.model_dump())
