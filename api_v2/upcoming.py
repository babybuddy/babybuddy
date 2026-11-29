"""Session-protected upcoming care projection."""

from ninja import Router, Schema
from api_v2.workspace import errors
from careplans.queries import upcoming

router = Router(tags=["Calendar"])


class AgendaItem(Schema):
    id: str
    title: str
    child: str
    at: str
    detail: str
    href: str


class UpcomingOutput(Schema):
    server_now: str
    until: str
    events: list[AgendaItem]
    doses: list[AgendaItem]


@router.get("/upcoming/", response=UpcomingOutput)
@errors
def upcoming_view(request, child_id: int | None = None):
    return upcoming(request.user, child_id)
