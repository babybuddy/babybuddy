"""Merge a read-only API export into the fixed local sandbox without deleting rows."""

from pathlib import Path
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from .local_snapshot import RESOURCE_MODELS, prepare_records


def merge_snapshot(snapshot, media_root, local_user):
    config = settings.DATABASES["default"]
    expected = Path(settings.BASE_DIR) / "data/local-sandbox/babybuddy.sqlite3"
    if (
        not getattr(settings, "LOCAL_SANDBOX", False)
        or config["ENGINE"] != "django.db.backends.sqlite3"
        or Path(config["NAME"]).resolve() != expected.resolve()
        or Path(media_root).resolve() != Path(settings.MEDIA_ROOT).resolve()
    ):
        raise ValidationError(
            "Merge requires the fixed local sandbox and media directory."
        )
    prepared = prepare_records(snapshot, media_root)
    counts = {}
    with transaction.atomic():
        audit = []
        for resource, rows in prepared.items():
            model = RESOURCE_MODELS[resource]
            created = updated = 0
            for original, tags in rows:
                values = dict(original)
                lookup = (
                    {"slug": values.pop("slug")}
                    if resource == "tags"
                    else {"pk": values.pop("id")}
                )
                if resource == "timers":
                    values["user_id"] = local_user.pk
                # Legacy API values without a unit remain explicitly unclassified.
                if resource in (
                    "weight",
                    "height",
                    "head-circumference",
                    "temperature",
                ):
                    values.setdefault("unit", "")
                instance, added = model.objects.update_or_create(
                    **lookup, defaults=values
                )
                created += int(added)
                updated += int(not added)
                if resource not in ("children", "tags", "app-data", "timers"):
                    instance.tags.set(tags)
                timestamps = {
                    key: value
                    for key, value in values.items()
                    if key in ("created", "updated", "last_used")
                }
                if timestamps:
                    audit.append((model, instance.pk, timestamps))
            counts[resource] = {"created": created, "updated": updated}
        for model, pk, timestamps in audit:
            model.objects.filter(pk=pk).update(**timestamps)
    return counts
