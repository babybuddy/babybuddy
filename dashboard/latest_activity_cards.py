"""Latest per-kind records independent of the paginated dashboard history."""

from django.utils import timezone
from core.models import Child
from dashboard.read_model import SOURCES, require_access, record_data

KINDS = {"baths", "changes", "feedings", "pumping", "sleep", "tummy-times", "notes"}


def latest_cards(user, child_id):
    require_access(user)
    child = Child.objects.get(pk=child_id)
    now = timezone.now()
    records = []
    for kind, model, timestamp, route in SOURCES:
        if kind not in KINDS or not user.has_perm(
            f"core.view_{model._meta.model_name}"
        ):
            continue
        row = (
            model.objects.filter(child=child, **{f"{timestamp}__lte": now})
            .order_by(f"-{timestamp}", "-pk")
            .prefetch_related("tags")
            .first()
        )
        if row is None:
            continue
        record = record_data(row, kind, timestamp, route, can_change=False, user=user)
        end = getattr(row, "end", None)
        record["is_breastfeeding"] = kind == "feedings" and row.method in (
            "left breast",
            "right breast",
            "both breasts",
        )
        record["elapsed_at"] = end.isoformat() if end and end <= now else record["at"]
        records.append(record)
    return records
