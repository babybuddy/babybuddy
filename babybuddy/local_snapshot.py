"""Restore API exports into an empty, explicitly isolated SQLite sandbox."""

import hashlib
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction

from core import models

RESOURCE_MODELS = {
    "children": models.Child,
    "tags": models.Tag,
    "bmi": models.BMI,
    "changes": models.DiaperChange,
    "feedings": models.Feeding,
    "head-circumference": models.HeadCircumference,
    "height": models.Height,
    "medication": models.Medication,
    "notes": models.Note,
    "pumping": models.Pumping,
    "sleep": models.Sleep,
    "temperature": models.Temperature,
    "timers": models.Timer,
    "tummy-times": models.TummyTime,
    "weight": models.Weight,
    "app-data": models.AppData,
}


def check_destination():
    """Refuse any destination other than the fixed sandbox SQLite database."""
    config = settings.DATABASES["default"]
    expected = Path(settings.BASE_DIR) / "data/local-sandbox/babybuddy.sqlite3"
    if (
        not getattr(settings, "LOCAL_SANDBOX", False)
        or config["ENGINE"] != "django.db.backends.sqlite3"
        or Path(config["NAME"]).resolve() != expected.resolve()
    ):
        raise ValidationError("Import requires the isolated sandbox settings.")
    if any(model.objects.exists() for model in RESOURCE_MODELS.values()):
        raise ValidationError("The sandbox must be empty. Existing data was preserved.")


def prepare_records(snapshot, media_root):
    """Validate export structure and media before starting database writes."""
    resources = snapshot["resources"]
    if set(resources) - RESOURCE_MODELS.keys():
        raise ValidationError("The snapshot contains unsupported resources.")
    media = snapshot.get("media", {})
    root = Path(media_root).resolve()
    prepared = {}
    for resource, model in RESOURCE_MODELS.items():
        fields = {field.name: field for field in model._meta.fields}
        rows = []
        for source in resources.get(resource, []):
            row = dict(source)
            tags = row.pop("tags", [])
            row.pop("duration", None)
            for key in ("picture", "image"):
                if not row.get(key):
                    continue
                asset = media[f"{resource}:{row['id']}:{key}"]
                path = (root / asset["path"]).resolve()
                if not path.is_relative_to(root) or not path.is_file():
                    raise ValidationError("A snapshot media file is missing or unsafe.")
                if hashlib.sha256(path.read_bytes()).hexdigest() != asset["sha256"]:
                    raise ValidationError("A snapshot media checksum does not match.")
                row[key] = asset["path"]
            if resource == "timers":
                row.pop("user", None)
            if set(row) - fields.keys():
                raise ValidationError("The snapshot contains unsupported fields.")
            values = {}
            for key, value in row.items():
                field = fields[key]
                values[field.attname] = (
                    value if field.is_relation else field.to_python(value)
                )
            rows.append((values, tags))
        prepared[resource] = rows
    return prepared


def restore_snapshot(snapshot, media_root, local_user):
    """Preserve source IDs and relationships without importing remote accounts."""
    check_destination()
    if Path(media_root).resolve() != Path(settings.MEDIA_ROOT).resolve():
        raise ValidationError("Media must be stored in the sandbox media directory.")
    prepared = prepare_records(snapshot, media_root)
    with transaction.atomic():
        check_destination()
        counts = {}
        audit_updates = []
        for resource, rows in prepared.items():
            model = RESOURCE_MODELS[resource]
            for values, tags in rows:
                if resource == "timers":
                    values["user_id"] = local_user.pk
                instance = model.objects.create(**values)
                if tags:
                    instance.tags.set(tags)
                # Preserve imported audit timestamps instead of auto_now values.
                timestamps = {
                    key: value
                    for key, value in values.items()
                    if key in ("created", "updated", "last_used")
                }
                if timestamps:
                    audit_updates.append((model, instance.pk, timestamps))
            counts[resource] = len(rows)
        # Assigning related tags updates last_used; restore audit dates last.
        for model, pk, timestamps in audit_updates:
            model.objects.filter(pk=pk).update(**timestamps)
    return counts
