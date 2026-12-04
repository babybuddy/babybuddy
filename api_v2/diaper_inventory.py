"""Session-authenticated inventory endpoints with explicit Django permissions."""

from typing import Literal
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils.translation import gettext as _
from ninja import Router, Schema
from pydantic import Field
from ninja.errors import HttpError
from core import diaper_inventory_services as services
from core.models import Child

router = Router(tags=["Diaper inventory"])


class SizeStock(Schema):
    id: str
    label: str
    balance: int


class SizeHistory(Schema):
    size: str
    changed_at: str


class InventorySummary(Schema):
    size_region: str
    alert_message: str
    status: str
    current_size: str | None
    available: int
    balance: int
    alert_days: int
    can_configure: bool
    can_adjust: bool
    sizes: list[SizeStock]
    history: list[SizeHistory]
    daily_average: float | None
    days_remaining: float | None
    estimated_end: str | None
    sample_days: int
    sample_records: int
    empty_days: int
    sufficient_data: bool
    time_zone: str
    server_now: str


class ProfileInput(Schema):
    size: str
    alert_days: int = Field(ge=0, le=365, strict=True)


class StockInput(Schema):
    size: str
    quantity: int = Field(ge=0, le=1000000, strict=True)
    operation: Literal["add", "set"]
    note: str = Field(default="", max_length=255)


def invoke(callback, *args):
    try:
        return callback(*args)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except Child.DoesNotExist:
        raise HttpError(404, _("Page not found."))
    except ValidationError as error:
        raise HttpError(400, " ".join(error.messages))


@router.get("/children/{child_id}/diaper-inventory/", response=InventorySummary)
def inventory(request, child_id: int):
    return invoke(services.summary, request.user, child_id)


@router.post(
    "/children/{child_id}/diaper-inventory/profile/", response=InventorySummary
)
def profile(request, child_id: int, payload: ProfileInput):
    invoke(services.configure, request.user, child_id, payload.size, payload.alert_days)
    return invoke(services.summary, request.user, child_id)


@router.post("/children/{child_id}/diaper-inventory/stock/", response=InventorySummary)
def stock(request, child_id: int, payload: StockInput):
    invoke(
        services.adjust,
        request.user,
        child_id,
        payload.size,
        payload.quantity,
        payload.operation,
        payload.note,
    )
    return invoke(services.summary, request.user, child_id)


class AlertItem(Schema):
    key: str
    title: str
    body: str
    child_id: int
    status: str
    href: str


class AlertOutput(Schema):
    server_now: str
    alerts: list[AlertItem]


@router.get("/diaper-inventory/alerts/", response=AlertOutput)
def alerts(request):
    from notifications.diaper_alerts import active_alerts

    return invoke(active_alerts, request.user)
