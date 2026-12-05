"""Typed, session-authenticated workspace transport contracts."""

from functools import wraps
from typing import Any
from django.contrib.auth import update_session_auth_hash
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_protect
from ninja import File, Form, Router, Schema
from ninja.files import UploadedFile
from ninja.errors import HttpError
from .offline import idempotent
from pydantic import Json
from dashboard.workspace import catalog, resources, accounts, timers

router = Router(tags=["Workspace"])


class ValuesInput(Schema):
    values: dict[str, str | bool | float | int | None]


class EntryInput(ValuesInput):
    values: Json[dict[str, str | bool | float | int | None]]
    timer_id: int | None = None
    bottle: bool = False
    remove_attachments: list[int] = []


class ConfirmationInput(Schema):
    confirmation: str = ""


class TimerStartInput(Schema):
    child_id: int | None = None


class TimerStatusOutput(Schema):
    id: int
    name: str
    child: str
    owner: str
    start_at: str
    server_now: str
    duration_seconds: int
    active: bool
    can_change: bool
    can_delete: bool
    can_convert: bool


class PasswordResetInput(ValuesInput):
    uid: str
    token: str


class OptionOutput(Schema):
    value: str | bool
    label: str
    image: str | None = None


class TagSuggestionOutput(Schema):
    name: str
    color: str
    usage_count: int = 0
    category: str = ""
    category_id: int | None = None


class FieldOutput(Schema):
    unit: str | None = None
    name: str
    label: str
    type: str
    required: bool
    disabled: bool
    help: str
    value: str | bool
    options: list[OptionOutput]
    file_url: str | None
    max_length: int | None
    step: str
    group: str | None = None
    min: str | None = None
    max: str | None = None
    advanced: bool = False
    suggestions: list[TagSuggestionOutput] = []
    quick_options: list[str] = []


class FieldsOutput(Schema):
    fields: list[FieldOutput]


class ResourceOutput(Schema):
    kind: str
    label: str
    group: str
    can_view: bool
    can_add: bool
    can_change: bool
    can_delete: bool


class PreferencesOutput(Schema):
    refresh_seconds: int
    hide_empty: bool
    hide_age_seconds: int | None


class WorkspaceOutput(Schema):
    can_milestones: bool = False
    can_create_milestones: bool = False
    can_custom_activities: bool = False
    resources: list[ResourceOutput]
    groups: list[dict[str, str]]
    can_administer: bool
    can_countdowns: bool
    preferences: PreferencesOutput


class AttachmentOutput(Schema):
    id: int
    name: str
    size: int
    is_image: bool
    url: str


class EntryOutput(FieldsOutput):
    instants: dict[str, str] = {}
    revision: str | None = None
    attachments: list[AttachmentOutput] = []
    uploads_enabled: bool = True
    id: int | None
    kind: str
    label: str
    can_change: bool
    can_delete: bool
    can_convert: bool
    active: bool
    start_at: str | None


class SavedOutput(Schema):
    id: int
    kind: str
    revision: str | None = None


class OkOutput(Schema):
    ok: bool


class RowOutput(Schema):
    details: list[dict[str, str]] = []
    duration_seconds: int = 0
    tags: list[str] = []
    notes: str = ""
    owner: str = ""
    id: int
    kind: str
    label: str
    name: str
    child: str
    at: str
    summary: str
    can_change: bool
    can_delete: bool
    active: bool


class ListOutput(Schema):
    count: int
    page: int
    page_size: int
    rows: list[RowOutput]


class HistoryOutput(Schema):
    count: int
    page: int
    page_size: int
    records: list[dict[str, Any]]


class CredentialsOutput(Schema):
    key: str
    device: str
    qr: str


def errors(handler):
    @wraps(handler)
    def wrapped(*args, **kwargs):
        try:
            return handler(*args, **kwargs)
        except PermissionDenied:
            raise HttpError(403, _("Permission denied."))
        except ObjectDoesNotExist:
            raise HttpError(404, _("Record not found."))
        except resources.InvalidForm as error:
            from django.http import JsonResponse

            return JsonResponse({"errors": error.errors}, status=422)
        except ProtectedError:
            raise HttpError(
                422,
                _("This record is linked to a confirmed dose and cannot be deleted."),
            )
        except ValidationError as error:
            from django.http import JsonResponse

            return JsonResponse(
                {"errors": getattr(error, "message_dict", {"__all__": error.messages})},
                status=422,
            )

    return wrapped


@router.get("/workspace/", response=WorkspaceOutput)
@errors
def workspace(request):
    from custom_activities.services import capabilities
    from core.milestones.services import can_view
    from core.milestones.custom import can_create

    return {
        "can_milestones": can_view(request.user),
        "can_create_milestones": can_create(request.user),
        "can_custom_activities": any(
            value["view"] for value in capabilities(request.user).values()
        ),
        "resources": catalog.catalog(request.user),
        "groups": [{"id": key, "label": str(label)} for key, label in catalog.GROUPS],
        "can_administer": request.user.is_staff,
        "can_countdowns": request.user.has_perm("core.view_child")
        and request.user.has_perm("countdowns.view_countdownactivity"),
        "preferences": accounts.preferences(request.user),
    }


@router.get("/workspace/history/", response=HistoryOutput)
@errors
def history(
    request,
    page: int = 1,
    child_id: int | None = None,
    search: str = "",
    kind: str = "",
    tag_id: int | None = None,
):
    if page < 1:
        raise HttpError(422, _("Invalid page."))
    return resources.history(request.user, page, child_id, search, kind, tag_id)


@router.get("/workspace/resources/{kind}/", response=ListOutput)
@errors
def entries(
    request, kind: str, page: int = 1, child_id: int | None = None, search: str = ""
):
    if page < 1:
        raise HttpError(422, _("Invalid page."))
    return resources.entries(request.user, kind, page, child_id, search)


@router.get("/workspace/forms/{kind}/", response=EntryOutput)
@errors
def new_entry(
    request,
    kind: str,
    child_id: int | None = None,
    timer_id: int | None = None,
    bottle: bool = False,
):
    return resources.entry(
        request.user, kind, child_id=child_id, timer_id=timer_id, bottle=bottle
    )


@router.get("/workspace/resources/{kind}/{pk}/", response=EntryOutput)
@errors
def entry(request, kind: str, pk: int):
    from dashboard.offline_revisions import entry_with_revision

    return entry_with_revision(request.user, kind, pk)


@router.post("/workspace/resources/{kind}/", response=SavedOutput)
@errors
@idempotent
def create(
    request,
    kind: str,
    payload: Form[EntryInput],
    picture: File[UploadedFile] = None,
    image: File[UploadedFile] = None,
    attachments: File[list[UploadedFile]] = None,
):
    saved = resources.save_entry(
        request.user,
        kind,
        payload.values,
        files={k: v for k, v in {"picture": picture, "image": image}.items() if v},
        timer_id=payload.timer_id,
        bottle=payload.bottle,
        uploads=attachments,
        remove_attachments=payload.remove_attachments,
    )
    if request.META.get("HTTP_X_OPERATION_KEY"):
        from dashboard.offline_revisions import entry_with_revision

        saved["revision"] = entry_with_revision(request.user, kind, saved["id"])[
            "revision"
        ]
    return saved


@router.post("/workspace/resources/{kind}/{pk}/", response=SavedOutput)
@errors
@idempotent
def update(
    request,
    kind: str,
    pk: int,
    payload: Form[EntryInput],
    picture: File[UploadedFile] = None,
    image: File[UploadedFile] = None,
    attachments: File[list[UploadedFile]] = None,
):
    from dashboard.offline_revisions import check_revision

    if request.META.get("HTTP_X_OPERATION_KEY"):
        check_revision(request.user, kind, pk, request.META.get("HTTP_X_BASE_REVISION"))
    saved = resources.save_entry(
        request.user,
        kind,
        payload.values,
        pk,
        uploads=attachments,
        remove_attachments=payload.remove_attachments,
        files={k: v for k, v in {"picture": picture, "image": image}.items() if v},
    )
    if request.META.get("HTTP_X_OPERATION_KEY"):
        from dashboard.offline_revisions import entry_with_revision

        saved["revision"] = entry_with_revision(request.user, kind, saved["id"])[
            "revision"
        ]
    return saved


@router.post("/workspace/resources/{kind}/{pk}/delete/", response=OkOutput)
@errors
@idempotent
def delete(request, kind: str, pk: int, payload: ConfirmationInput):
    from dashboard.offline_revisions import check_revision

    if request.META.get("HTTP_X_OPERATION_KEY"):
        check_revision(
            request.user,
            kind,
            pk,
            request.META.get("HTTP_X_BASE_REVISION"),
            delete=True,
        )
    return resources.delete_entry(request.user, kind, pk, payload.confirmation)


@router.post("/workspace/timers/{pk}/restart/", response=SavedOutput)
@errors
@idempotent
def restart(request, pk: int):
    return resources.restart_timer(request.user, pk)


@router.get("/workspace/timers/{pk}/status/", response=TimerStatusOutput)
@errors
def timer_status(request, pk: int):
    return timers.status(request.user, pk)


@router.post("/workspace/timers/start/", response=SavedOutput)
@errors
@idempotent
def timer_start(request, payload: TimerStartInput):
    return timers.quick_start(request.user, payload.child_id)


@router.post("/workspace/users/{pk}/unlock/", response=OkOutput)
@errors
def unlock(request, pk: int):
    return accounts.unlock_user(request.user, pk)


@router.get("/workspace/account/{section}/", response=FieldsOutput)
@errors
def account(request, section: str):
    return accounts.account_fields(request.user, section)


@router.post("/workspace/account/{section}/", response=OkOutput)
@errors
def save_account(request, section: str, payload: ValuesInput):
    result = accounts.save_account(request.user, section, payload.values)
    if section == "password":
        update_session_auth_hash(request, request.user)
    return result


@router.post("/workspace/credentials/", response=CredentialsOutput)
@errors
def credentials(request, regenerate: bool = False):
    cookies = (
        {"ingress_session": request.COOKIES.get("ingress_session")}
        if getattr(request, "is_homeassistant_ingress_request", False)
        else {}
    )
    result = accounts.api_credentials(
        request.user, request.build_absolute_uri("/"), regenerate, cookies
    )
    from django.http import JsonResponse

    response = JsonResponse(result)
    response["Cache-Control"] = "no-store"
    return response


@router.get("/workspace/password-reset/", auth=None, response=FieldsOutput)
def reset_fields(request):
    return accounts.reset_fields()


@router.post("/workspace/password-reset/", auth=None, response=OkOutput)
@csrf_protect
@errors
def request_reset(request, payload: ValuesInput):
    return accounts.request_reset(
        payload.values, request.get_host(), request.is_secure()
    )


@router.get(
    "/workspace/password-reset/{uid}/{token}/", auth=None, response=FieldsOutput
)
@errors
def reset_form(request, uid: str, token: str):
    return accounts.reset_password(uid, token)


@router.post("/workspace/password-reset/confirm/", auth=None, response=OkOutput)
@csrf_protect
@errors
def confirm_reset(request, payload: PasswordResetInput):
    return accounts.reset_password(payload.uid, payload.token, payload.values)
