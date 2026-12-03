"""Explicit, transactional conversion of legacy measurements, with a backup."""

import json
import os
from contextlib import closing
from django.db import transaction
from audit.recording import audited_update
from .measurement_units import convert, CANONICAL, DEFAULTS

RESOURCES = (
    ("Weight", "weight", "weight"),
    ("Height", "height", "length"),
    ("HeadCircumference", "head_circumference", "length"),
    ("Temperature", "temperature", "temperature"),
)


def conversion_plan(records, field, quantity, source):
    changes = []
    for record in records:
        unit = record["unit"] or source
        value = convert(record[field], unit, CANONICAL[quantity], quantity)
        if value < 0 or (quantity != "temperature" and value == 0):
            raise ValueError(f"Invalid measurement: {field} #{record['id']}")
        if record["unit"] != CANONICAL[quantity]:
            changes.append(
                {"id": record["id"], field: value, "unit": CANONICAL[quantity]}
            )
    return changes


def write_backup(path, snapshot):
    # Exclusive creation avoids destroying an earlier backup; readings are private.
    with closing(
        os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w")
    ) as output:
        json.dump(snapshot, output, default=str, ensure_ascii=False)


def convert_database(
    registry, *, database="default", sources=None, apply=False, backup=None
):
    sources = sources or DEFAULTS
    if apply and not backup:
        raise ValueError("An unused backup file path is required with --apply.")
    with transaction.atomic(using=database):
        snapshot, plans = {}, {}
        for name, field, quantity in RESOURCES:
            model = registry.get_model("core", name)
            query = model.objects.using(database).order_by("pk")
            if apply:
                query = query.select_for_update()
            records = list(query.values())
            snapshot[name] = records
            plans[name] = conversion_plan(records, field, quantity, sources[quantity])
        if apply and any(plans.values()):
            write_backup(backup, {"format": 1, "sources": sources, "records": snapshot})
            for name, rows in plans.items():
                model = registry.get_model("core", name)
                for row in rows:
                    audited_update(
                        model.objects.using(database).filter(pk=row["id"]),
                        **{key: value for key, value in row.items() if key != "id"},
                    )
        return {name: len(rows) for name, rows in plans.items()}
