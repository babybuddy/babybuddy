"""Latest activity starts, independent of dashboard history pagination."""

from django.db.models import Max

from core import models


def latest_activities(user, now, child_id=None):
    result = []
    for kind, model, field in (
        ("feedings", models.Feeding, "start"),
        ("sleep", models.Sleep, "start"),
        ("changes", models.DiaperChange, "time"),
    ):
        if not user.has_perm(f"core.view_{model._meta.model_name}"):
            continue
        query = model.objects.filter(**{f"{field}__lte": now})
        if child_id is not None:
            query = query.filter(child_id=child_id)
        for row in query.order_by().values("child_id").annotate(at=Max(field)):
            result.append(
                {"child_id": row["child_id"], "kind": kind, "at": row["at"].isoformat()}
            )
    return result
