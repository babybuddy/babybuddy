"""Typed session/CSRF-protected custom activity API."""

from datetime import datetime
from functools import wraps
from typing import Literal
from uuid import UUID
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.db import IntegrityError
from django.http import JsonResponse
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_protect
from ninja import Router, Schema
from ninja.errors import HttpError
from .offline import idempotent
from pydantic import AwareDatetime, ConfigDict, Field
from custom_activities import schedules, services
from custom_activities.domain import ActivityConflict, InvalidActivity

router = Router(tags=["Custom activities"])


class StrictSchema(Schema):
    model_config = ConfigDict(extra="forbid")


class ClassificationInput(StrictSchema):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=10000)
    icon: Literal[
        "",
        "custom-activities",
        "movement",
        "sensory",
        "music",
        "stories",
        "building",
        "imagination",
        "nature",
        "connection",
        "development-areas",
    ] = ""
    archived: bool = False
    version: int = Field(default=1, ge=1)


class ClassificationOutput(ClassificationInput):
    id: int


class AreaOutput(Schema):
    id: int
    name: str


class OptionInput(StrictSchema):
    id: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=120)


class ActivityField(StrictSchema):
    id: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=120)
    kind: Literal["text", "multiline", "number", "boolean", "choice", "task"]
    required: bool = False
    options: list[OptionInput] = Field(default_factory=list, max_length=30)


class Guidance(StrictSchema):
    description: str = Field(default="", max_length=10000)
    materials: str = Field(default="", max_length=10000)
    instructions: str = Field(default="", max_length=10000)
    precautions: str = Field(default="", max_length=10000)
    minimum_age: int | None = Field(default=None, ge=0, le=216)
    maximum_age: int | None = Field(default=None, ge=0, le=216)
    suggested_minutes: int | None = Field(default=None, ge=1, le=1440)


class DefinitionInput(StrictSchema):
    name: str = Field(min_length=1, max_length=120)
    category_id: int = Field(gt=0)
    area_ids: list[int] = Field(default_factory=list, max_length=100)
    guidance: Guidance = Field(default_factory=Guidance)
    fields: list[ActivityField] = Field(default_factory=list, max_length=20)
    archived: bool = False
    version: int = Field(default=1, ge=1)


class DefinitionOutput(Schema):
    id: int
    version: int
    revision_id: int
    name: str
    category_id: int
    category_name: str
    category_archived: bool
    archived: bool
    areas: list[AreaOutput]
    guidance: Guidance
    fields: list[ActivityField]


class Permissions(Schema):
    view: bool
    add: bool
    change: bool
    delete: bool


class CatalogOutput(Schema):
    permissions: dict[str, Permissions]
    categories: list[ClassificationOutput]
    areas: list[ClassificationOutput]
    definitions: list[DefinitionOutput]


class StartInput(StrictSchema):
    request_id: UUID
    revision_id: int = Field(gt=0)
    child_id: int = Field(gt=0)
    started_at: datetime


class FinishInput(StrictSchema):
    version: int = Field(ge=1)
    ended_at: datetime
    notes: str = Field(default="", max_length=10000)
    answers: dict[str, str | bool | int | None] = Field(
        default_factory=dict, max_length=20
    )


class EntryOutput(Schema):
    child_name: str
    id: int
    definition_id: int
    revision_id: int
    name: str
    category_id: int
    category_name: str
    child_id: int
    started_at: datetime
    ended_at: datetime | None
    duration_seconds: float | None
    notes: str
    answers: dict[str, str | bool | int | None]
    fields: list[ActivityField]
    areas: list[AreaOutput]
    version: int


class RecordsOutput(Schema):
    items: list[EntryOutput]
    total: int
    page: int
    page_size: int
    server_now: datetime


def errors(handler):
    @wraps(handler)
    def wrapped(*args, **kwargs):
        try:
            return handler(*args, **kwargs)
        except PermissionDenied as error:
            raise HttpError(403, _("Permission denied.")) from error
        except ObjectDoesNotExist as error:
            raise HttpError(404, _("Record not found.")) from error
        except (ActivityConflict, IntegrityError):
            return JsonResponse(
                {
                    "errors": {
                        "__all__": [
                            _(
                                "This record changed or already exists. Refresh and try again."
                            )
                        ]
                    }
                },
                status=409,
            )
        except (InvalidActivity, ValidationError):
            return JsonResponse(
                {"errors": {"__all__": [_("Check the activity fields and times.")]}},
                status=422,
            )

    return wrapped


@router.get("/custom-activities/", response=CatalogOutput)
@errors
def catalog(request):
    return services.catalog(request.user)


@router.post("/custom-activities/catalog/{kind}/", response=ClassificationOutput)
@csrf_protect
@errors
@idempotent
def create_classification(
    request, kind: Literal["categories", "areas"], payload: ClassificationInput
):
    return services.save_classification(request.user, kind, payload.model_dump())


@router.post("/custom-activities/catalog/{kind}/{pk}/", response=ClassificationOutput)
@csrf_protect
@errors
@idempotent
def update_classification(
    request, kind: Literal["categories", "areas"], pk: int, payload: ClassificationInput
):
    return services.save_classification(request.user, kind, payload.model_dump(), pk)


@router.post("/custom-activities/definitions/", response=DefinitionOutput)
@csrf_protect
@errors
@idempotent
def create_definition(request, payload: DefinitionInput):
    return services.save_definition(request.user, payload.model_dump())


@router.post("/custom-activities/definitions/{pk}/", response=DefinitionOutput)
@csrf_protect
@errors
@idempotent
def update_definition(request, pk: int, payload: DefinitionInput):
    return services.save_definition(request.user, payload.model_dump(), pk)


@router.get("/custom-activities/entries/", response=RecordsOutput)
@errors
def records(
    request,
    child_id: int | None = None,
    page: int = 1,
    status: Literal["all", "running", "completed"] = "all",
    definition_id: int | None = None,
):
    if page < 1 or page > 100000:
        raise HttpError(422, _("Invalid page."))
    return services.records(request.user, child_id, page, status, definition_id)


@router.post("/custom-activities/start/", response=EntryOutput)
@csrf_protect
@errors
@idempotent
def start(request, payload: StartInput):
    return services.start(request.user, payload.model_dump())


@router.post("/custom-activities/entries/{pk}/finish/", response=EntryOutput)
@csrf_protect
@errors
@idempotent
def finish(request, pk: int, payload: FinishInput):
    return services.finish(request.user, pk, payload.model_dump())


class ScheduleKey(StrictSchema):
    definition_id: int = Field(gt=0)
    version: int = Field(ge=0)


class WeeklyRule(ScheduleKey):
    weekdays: list[Literal[0, 1, 2, 3, 4, 5, 6]] = Field(min_length=1, max_length=7)
    at: str = Field(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
    zone: str = Field(min_length=1, max_length=100)


class ScheduleInput(WeeklyRule):
    paused: bool = False
    child_id: int = Field(gt=0)


class ScheduleOutput(WeeklyRule):
    planned_at: datetime | None
    today: bool


class Decision(ScheduleKey):
    child_id: int = Field(gt=0)
    action: Literal["start", "skip"]
    planned_at: AwareDatetime


@router.get("/custom-activities/schedules/", response=list[ScheduleOutput])
@errors
def weekly_agenda(request, child_id: int):
    return schedules.agenda(request.user, child_id)


@router.post("/custom-activities/schedules/", response=bool)
@csrf_protect
@errors
def save_schedule(request, payload: ScheduleInput):
    schedules.save(request.user, **payload.model_dump())
    return True


@router.post("/custom-activities/schedules/decision/", response=dict[str, int | None])
@csrf_protect
@errors
def decide(request, payload: Decision):
    return {"entry_id": schedules.handle(request.user, **payload.model_dump())}
