"""Elapsed timers preserve the quick-start and conversion flow of the classic UI."""

from django.db import transaction
from django.utils import timezone
from core import models
from .catalog import allowed, resolve
from .resources import save_entry


def status(user, pk):
    resource = resolve(user, "timers", "view")
    timer = resource.model.objects.select_related("user", "child").get(pk=pk)
    now = timezone.now()
    return {
        "id": timer.pk,
        "name": str(timer),
        "child": str(timer.child) if timer.child else "",
        "owner": timer.user_username,
        "start_at": timer.start.isoformat(),
        "server_now": now.isoformat(),
        "duration_seconds": max(0, int((now - timer.start).total_seconds())),
        "active": timer.active,
        "can_change": allowed(user, resource, "change"),
        "can_delete": allowed(user, resource, "delete"),
        "can_convert": timer.active and timer.can_be_consumed_by(user),
    }


@transaction.atomic
def quick_start(user, child_id=None):
    resolve(user, "timers", "add")
    if child_id is not None:
        child = models.Child.objects.get(pk=child_id)
    else:
        child = (
            models.Child.objects.first() if models.Child.objects.count() == 1 else None
        )
    return save_entry(
        user,
        "timers",
        {
            "child": child.pk if child else "",
            "name": "",
            "start": timezone.now().isoformat(),
        },
    )
