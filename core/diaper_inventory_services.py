"""Authorized inventory use cases and the authoritative client projection."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from dashboard.workspace.catalog import require_active
from .diaper_inventory import SIZE_IDS, regional_catalog, forecast
from .diaper_inventory_models import DiaperProfile, DiaperSizeHistory, DiaperStock
from .diaper_inventory_tracking import move
from .models import Child, DiaperChange


def authorize(user, permission=None):
    require_active(user)
    permissions = ["core.view_child", "core.view_diaperchange"]
    if permission:
        permissions.append(permission)
    if not all(user.has_perm(item) for item in permissions):
        raise PermissionDenied


def validate_size(size):
    if size not in SIZE_IDS:
        raise ValidationError(_("Select a valid diaper size."))


@transaction.atomic
def configure(user, child_id, size, alert_days):
    authorize(user, "core.change_child")
    validate_size(size)
    if type(alert_days) is not int or not 0 <= alert_days <= 365:
        raise ValidationError(_("Alert days must be between 0 and 365."))
    Child.objects.select_for_update().get(pk=child_id)
    profile, created = DiaperProfile.objects.get_or_create(
        child_id=child_id, defaults={"current_size": size, "alert_days": alert_days}
    )
    if created or profile.current_size != size:
        DiaperSizeHistory.objects.create(
            child_id=child_id,
            size=size,
            changed_at=profile.activated_at if created else timezone.now(),
        )
    profile.current_size, profile.alert_days = size, alert_days
    profile.save(update_fields=["current_size", "alert_days"])


@transaction.atomic
def adjust(user, child_id, size, quantity, operation, note=""):
    authorize(user, "core.change_diaperchange")
    validate_size(size)
    if (
        type(quantity) is not int
        or not 0 <= quantity <= 1000000
        or operation not in ("add", "set")
    ):
        raise ValidationError(_("Enter a whole quantity between 0 and 1000000."))
    if operation == "add" and quantity == 0:
        raise ValidationError(_("Enter at least one diaper."))
    if operation == "set" and not note.strip():
        raise ValidationError(_("Explain the stock correction."))
    Child.objects.select_for_update().get(pk=child_id)
    stock, _created = DiaperStock.objects.get_or_create(child_id=child_id, size=size)
    delta = quantity if operation == "add" else quantity - stock.balance
    move(stock.pk, delta, operation, "default", actor=user, note=note[:255])


def summary(user, child_id):
    authorize(user)
    from notifications.diaper_alerts import refresh, message

    alert, state = refresh(child_id)
    if alert.status in ("low", "empty"):
        state["status"] = alert.status
    from core.diaper_size_services import size_forecast

    return state | {
        "size_forecast": size_forecast(
            user, child_id, state["current_size"], timezone.now()
        ),
        "can_configure": user.has_perm("core.change_child"),
        "can_adjust": user.has_perm("core.change_diaperchange"),
        "alert_message": message(state) if alert.status in ("low", "empty") else "",
    }


def projection(child_id):
    child = Child.objects.get(pk=child_id)
    profile = DiaperProfile.objects.filter(child=child).first()
    balances = dict(
        DiaperStock.objects.filter(child=child).values_list("size", "balance")
    )
    current = profile.current_size if profile else None
    balance = balances.get(current, 0)
    region, size_labels = regional_catalog(translation.get_language())
    now = timezone.now()
    # Earliest observation defines the first partial day; all observations are
    # needed only within the bounded window for counts.
    entries = DiaperChange.objects.filter(child=child, time__lte=now, reusable=False)
    first = entries.order_by("time").values_list("time", flat=True).first()
    times = list(
        entries.filter(time__gte=now - timezone.timedelta(days=16)).values_list(
            "time", flat=True
        )
    )
    if first and first not in times:
        times.append(first)
    result = forecast(
        times,
        balance,
        now,
        timezone.get_current_timezone(),
        profile.alert_days if profile else 3,
    )
    return {
        **result,
        "status": result["status"] if profile else "unconfigured",
        "current_size": current,
        "size_region": region,
        "available": max(0, balance),
        "balance": balance,
        "alert_days": profile.alert_days if profile else 3,
        "can_configure": False,
        "can_adjust": False,
        "sizes": [
            {"id": size, "label": size_labels[size], "balance": balances.get(size, 0)}
            for size in SIZE_IDS
        ],
        "history": [
            {"size": item.size, "changed_at": item.changed_at.isoformat()}
            for item in DiaperSizeHistory.objects.filter(child=child)
        ],
        "time_zone": str(timezone.get_current_timezone()),
        "server_now": now.isoformat(),
    }
