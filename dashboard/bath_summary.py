"""Latest bath across the full history, independent of the selected day."""

from django.utils import timezone
from core.models import Bath, Child
from dashboard.workspace.catalog import resolve


def bath_summary(user, child_id):
    resolve(user, "baths", "view")
    Child.objects.get(pk=child_id)
    latest = Bath.objects.filter(child_id=child_id).order_by("-time", "-pk").first()
    now = timezone.now()
    return {
        "latest_at": latest.time.isoformat() if latest else None,
        "elapsed_seconds": (
            max(0, (now - latest.time).total_seconds()) if latest else None
        ),
        "server_now": now.isoformat(),
    }
