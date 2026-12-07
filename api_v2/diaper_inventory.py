"""Session-authenticated inventory endpoints with explicit Django permissions."""

from typing import Literal
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils.translation import gettext as _
from ninja import Router, Schema
from pydantic import Field
from ninja.errors import HttpError
from .offline import idempotent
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


class SizeReferenceSource(Schema):
    name: str
    url: str
    min_kg: float | None
    max_kg: float | None


class SizeReference(Schema):
    kind: str = "average"
    brand: str = ""
    min_kg: float | None
    max_kg: float | None
    sources: list[SizeReferenceSource]
    checked_on: str


class SizeForecast(Schema):
    status: str
    reference: SizeReference | None
    next_size: str | None
    latest_weight_kg: float | None
    latest_on: str | None
    estimated_weight_kg: float | None
    estimated_on: str
    change_on: str | None
    days_until_change: int | None
    horizon_days: int | None
    valid_until: str | None


class InventorySummary(Schema):
    size_forecast: SizeForecast | None = None
    revision: str | None = None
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


def inventory_revision(data):
    from dashboard.offline_operations import fingerprint

    return fingerprint(
        {key: data[key] for key in ("current_size", "alert_days", "sizes")}
    )


def check_inventory_revision(request, child_id):
    if not request.META.get("HTTP_X_OPERATION_KEY"):
        return
    from dashboard.offline_operations import OperationConflict
    from dashboard.offline_revisions import RevisionRequired

    expected = request.META.get("HTTP_X_BASE_REVISION")
    if not expected:
        raise RevisionRequired
    # configure/adjust use this same lock, including requests from older clients.
    Child.objects.select_for_update().get(pk=child_id)
    current = invoke(services.summary, request.user, child_id)
    if expected != inventory_revision(current):
        raise OperationConflict("The inventory changed on another device.")


@router.get("/children/{child_id}/diaper-inventory/", response=InventorySummary)
def inventory(request, child_id: int):
    data = invoke(services.summary, request.user, child_id)
    return {**data, "revision": inventory_revision(data)}


@router.post(
    "/children/{child_id}/diaper-inventory/profile/", response=InventorySummary
)
@idempotent
def profile(request, child_id: int, payload: ProfileInput):
    check_inventory_revision(request, child_id)
    invoke(services.configure, request.user, child_id, payload.size, payload.alert_days)
    return invoke(services.summary, request.user, child_id)


@router.post("/children/{child_id}/diaper-inventory/stock/", response=InventorySummary)
@idempotent
def stock(request, child_id: int, payload: StockInput):
    if payload.operation == "set":
        check_inventory_revision(request, child_id)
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
