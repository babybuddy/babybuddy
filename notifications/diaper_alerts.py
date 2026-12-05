"""Durable, transition-based diaper alerts shared by Web Push and Android."""

from datetime import timedelta
from django.db import transaction
from django.utils import timezone, translation
from django.utils.formats import number_format
from django.utils.translation import gettext as _, ngettext
from core.diaper_inventory_models import (
    DiaperProfile,
    DiaperInventoryAlert,
    DiaperStockMovement,
)
from core.diaper_inventory_services import authorize, projection
from core.diaper_inventory import regional_catalog
from .models import PushSubscription, NotificationDelivery
from .services import eligible


def message(state):
    _region, labels = regional_catalog(translation.get_language())
    size = labels[state["current_size"]]
    if state["status"] == "empty":
        return _("Your diaper stock in size %(size)s is empty.") % {"size": size}
    if state["days_remaining"] is None:
        return _("Your diaper stock in size %(size)s is low.") % {"size": size}
    days = round(float(state["days_remaining"]), 1)
    return ngettext(
        "At the current rate, your size %(size)s diapers should last %(days)s more day.",
        "At the current rate, your size %(size)s diapers should last %(days)s more days.",
        1 if days == 1 else 2,
    ) % {
        "size": size,
        "days": number_format(days, decimal_pos=0 if days.is_integer() else 1),
    }


@transaction.atomic
def refresh(child_id):
    from core.models import Child

    Child.objects.select_for_update().get(pk=child_id)
    state = projection(child_id)
    alert, _created = DiaperInventoryAlert.objects.get_or_create(child_id=child_id)
    status = state["status"] if state["status"] in ("low", "empty") else "ok"
    replenished = DiaperStockMovement.objects.filter(
        stock__child_id=child_id,
        stock__size=alert.size,
        reason__in=("add", "set"),
        delta__gt=0,
        created_at__gt=alert.updated_at,
    ).exists()
    if (
        alert.status in ("low", "empty")
        and alert.size == state["current_size"]
        and not replenished
    ):
        status = "empty" if state["balance"] <= 0 else "low"
    if (alert.status, alert.size) != (status, state["current_size"] or ""):
        alert.status, alert.size = status, state["current_size"] or ""
        alert.revision += 1
        alert.updated_at = timezone.now()
        alert.save()
    elif replenished:
        alert.updated_at = timezone.now()
        alert.save(update_fields=["updated_at"])
    return alert, state


def payload(alert, state):
    return {
        "key": f"diaper:{alert.child_id}:{alert.revision}",
        "title": _("Diaper inventory"),
        "body": message(state),
        "child_id": alert.child_id,
        "status": alert.status,
        "href": f"/#/resources/changes?child_id={alert.child_id}",
    }


def active_alerts(user):
    authorize(user)
    rows = []
    for child_id in DiaperProfile.objects.values_list("child_id", flat=True):
        alert, state = refresh(child_id)
        if alert.status in ("low", "empty"):
            rows.append(payload(alert, state))
    return {"server_now": timezone.now().isoformat(), "alerts": rows}


def current_delivery(delivery):
    if not delivery.payload:
        return True
    parts = delivery.event_key.split(":")
    return (
        len(parts) == 3
        and parts[0] == "diaper"
        and DiaperInventoryAlert.objects.filter(
            child_id=parts[1], revision=parts[2], status__in=("low", "empty")
        ).exists()
    )


def enqueue_diaper_alerts():
    now = timezone.now()
    for child_id in DiaperProfile.objects.values_list("child_id", flat=True):
        alert, state = refresh(child_id)
        if alert.status not in ("low", "empty"):
            continue
        for sub in PushSubscription.objects.filter(active=True).select_related("user"):
            if not eligible(sub, "core.view_diaperchange"):
                continue
            with translation.override(sub.language):
                body = payload(alert, state)
            NotificationDelivery.objects.get_or_create(
                event_key=body["key"],
                subscription=sub,
                defaults={
                    "activity_id": 0,
                    "payload": body,
                    "permission": "core.view_diaperchange",
                    "expires_at": now + timedelta(days=1),
                    "next_attempt_at": now,
                },
            )
