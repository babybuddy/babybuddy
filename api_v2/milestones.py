"""Session authentication and explicit CSRF protection for milestone writes."""

from datetime import date
from typing import Literal
from django.views.decorators.csrf import csrf_protect
from ninja import Router, Schema
from .offline import idempotent
from pydantic import ConfigDict, Field
from api_v2.workspace import errors, FieldsOutput
from core.milestones import services, custom

router = Router(tags=["Developmental milestones"])


class MilestoneRow(Schema):
    code: str
    text: str
    description: str = ""
    source: str
    source_url: str
    reference_type: Literal[
        "assessment_band", "achievement_window", "by_age", "at_age", "guidance_band"
    ]
    starts_on: date | None
    expected_on: date
    achieved_on: date | None
    status: Literal["expected", "overdue", "achieved"]


class MilestonePage(Schema):
    items: list[MilestoneRow]
    window_start: date
    window_end: date
    birth_date: date
    selected_day: date
    can_mark: bool
    can_clear: bool


class ObservationInput(Schema):
    model_config = ConfigDict(extra="forbid")
    child_id: int = Field(gt=0)
    code: str = Field(min_length=1, max_length=80)
    day: date
    achieved: bool


@router.get("/milestones/", response=MilestonePage)
@errors
def listing(request, child_id: int, day: date):
    return services.listing(request.user, child_id, day)


@router.post("/milestones/observation/", response={200: dict[str, bool]})
@csrf_protect
@errors
@idempotent
def observation(request, payload: ObservationInput):
    services.record(request.user, **payload.model_dump())
    return {"saved": True}


class DefinitionInput(Schema):
    seen_before: bool = False
    child_id: int | None = Field(default=None, gt=0)
    achieved_on: date | None = None
    model_config = ConfigDict(extra="forbid")
    name: str
    description: str = ""
    minimum_months: str | float
    maximum_months: str | float
    source_name: str = ""
    source_url: str = ""


class DefinitionCreated(Schema):
    code: str


@router.get("/milestones/definitions/form/", response=FieldsOutput)
@errors
def definition_form(request):
    return custom.form_fields(request.user)


@router.post("/milestones/definitions/", response=DefinitionCreated)
@csrf_protect
@errors
@idempotent
def create_definition(request, payload: DefinitionInput):
    return custom.create(
        request.user,
        payload.model_dump(exclude={"seen_before", "child_id", "achieved_on"}),
        seen_before=payload.seen_before,
        child_id=payload.child_id,
        achieved_on=payload.achieved_on,
    )
