"""Session-authenticated, administrator-only audit queries."""

from datetime import date, datetime
from typing import Any

from django.http import JsonResponse
from ninja import Router, Schema
from ninja.security import django_auth

from audit.queries import list_events
from .workspace import errors

router = Router(tags=["Audit trail"], auth=django_auth)


class AuditChange(Schema):
    field: str
    label: str
    type: str
    before: Any
    after: Any
    before_label: str | None = None
    after_label: str | None = None


class AuditRow(Schema):
    id: int
    occurred_at: datetime
    actor_id: str
    actor_name: str
    source: str
    app_id: str
    app_name: str
    action: str
    action_label: str
    resource: str
    resource_label: str
    object_id: str
    child_id: str
    changes: list[AuditChange]


class AuditAction(Schema):
    value: str
    label: str


class AuditPage(Schema):
    count: int
    page: int
    pages: int
    events: list[AuditRow]
    actions: list[AuditAction]
    resources: list[AuditAction]


@router.get("/audit/", response=AuditPage)
@errors
def index(
    request,
    page: int = 1,
    actor: str = "",
    child_id: str = "",
    action: str = "",
    resource: str = "",
    object_id: str = "",
    since: date | None = None,
    until: date | None = None,
):
    result = list_events(
        request.user,
        app_session="connected_app" in request.session,
        page=page,
        actor=actor,
        child_id=child_id,
        action=action,
        resource=resource,
        object_id=object_id,
        since=since,
        until=until,
    )
    response = JsonResponse(result)
    response["Cache-Control"] = "no-store"
    return response
