"""Exchange an app credential for a CSRF-protected, revocable mobile session."""

from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_protect
from ninja import Router, Schema
from ninja.errors import HttpError
from pydantic import Field

from babybuddy.connected_sessions import establish
from .dashboard import SessionOutput, session

router = Router(tags=["App pairing"])


class PairInput(Schema):
    key: str = Field(min_length=1, max_length=128)


@router.post("/session/connect/", auth=None, response=SessionOutput)
@csrf_protect
def connect(request, payload: PairInput):
    try:
        establish(request, payload.key)
    except PermissionDenied:
        raise HttpError(401, _("Invalid token."))
    response = JsonResponse(session(request))
    response["Cache-Control"] = "no-store"
    return response
