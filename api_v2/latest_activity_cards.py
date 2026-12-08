"""Authenticated, permission-filtered activity card summaries."""

from django.core.exceptions import PermissionDenied
from django.utils.translation import gettext as _
from ninja import Router
from ninja.errors import HttpError
from core.models import Child
from api_v2.dashboard import RecordOutput
from dashboard.latest_activity_cards import latest_cards

router = Router(tags=["Dashboard"])


class LatestRecordOutput(RecordOutput):
    elapsed_at: str
    is_breastfeeding: bool


@router.get("/overview/latest-activities/", response=list[LatestRecordOutput])
def latest(request, child_id: int):
    try:
        return latest_cards(request.user, child_id)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except Child.DoesNotExist:
        raise HttpError(404, _("Page not found."))
