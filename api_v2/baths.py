"""Session-authenticated bath summary; CRUD uses workspace permissions."""

from django.core.exceptions import PermissionDenied
from django.utils.translation import gettext as _
from ninja import Router, Schema
from ninja.errors import HttpError
from core.models import Child
from dashboard.bath_summary import bath_summary

router = Router(tags=["Baths"])


class BathSummary(Schema):
    latest_at: str | None
    elapsed_seconds: float | None
    server_now: str


@router.get("/baths/summary/", response=BathSummary)
def summary(request, child_id: int):
    try:
        return bath_summary(request.user, child_id)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except Child.DoesNotExist:
        raise HttpError(404, _("Page not found."))
