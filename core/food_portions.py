"""Validate user-entered food portions independently of persistence."""

import json
from core.food_catalog import normalize_food
from core.feeding_quantities import FACTORS, CANONICAL, convert


def parse_portions(value):
    try:
        rows = json.loads(value or "[]")
        if not isinstance(rows, list) or len(rows) > 50:
            raise ValueError
        result, seen = [], set()
        for row in rows:
            name, key = normalize_food(row["name"])
            if key in seen:
                raise ValueError
            seen.add(key)
            rating = row.get("rating")
            if rating is not None and (
                isinstance(rating, bool)
                or not isinstance(rating, int)
                or not 1 <= rating <= 5
            ):
                raise ValueError
            raw = row.get("amount")
            kind = next(
                (kind for kind, units in FACTORS.items() if row.get("unit") in units),
                "",
            )
            amount = None
            if raw not in (None, ""):
                if not kind or isinstance(raw, bool):
                    raise ValueError
                amount = convert(float(raw), kind, row["unit"], CANONICAL[kind])
            result.append(
                {
                    "name": name,
                    "key": key,
                    "amount": amount,
                    "amount_kind": kind if amount is not None else "",
                    "rating": rating,
                }
            )
        return result
    except (ValueError, TypeError, KeyError, StopIteration):
        raise ValueError(
            "Enter up to 50 different foods with valid quantities and units."
        ) from None
