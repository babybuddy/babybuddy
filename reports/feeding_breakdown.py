"""Descriptive feeding categories without inferring bilateral durations."""

from datetime import timezone
from math import isfinite

METHODS = ("left breast", "right breast", "both breasts")


def feeding_breakdown(rows, lower, upper):
    lower, upper = lower.astimezone(timezone.utc), upper.astimezone(timezone.utc)
    sides = {method: dict(count=0, seconds=0) for method in METHODS}
    amounts = {}
    for row in rows:
        start = row["start"].astimezone(timezone.utc)
        end = row["end"].astimezone(timezone.utc)
        started = lower <= start < upper
        if row["method"] in sides:
            side = sides[row["method"]]
            side["count"] += int(started)
            side["seconds"] += max(
                0, (min(end, upper) - max(start, lower)).total_seconds()
            )
        elif started:
            portions = row["foods"] if row["type"] == "solid food" else []
            for portion in portions or [row]:
                value, kind = portion["amount"], portion["amount_kind"]
                if (
                    kind not in ("volume", "weight")
                    or value is None
                    or not isfinite(value)
                    or value < 0
                ):
                    continue
                item = amounts.setdefault(
                    row["type"], dict(type=row["type"], volume=None, weight=None)
                )
                item[kind] = (item[kind] or 0) + value
    return dict(sides=sides, amounts=list(amounts.values()))
