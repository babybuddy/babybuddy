"""User-supplied commercial size ranges, independent of persistence and HTTP."""

from math import isfinite
from .diaper_inventory import SIZE_IDS


def valid_limits(value):
    if not isinstance(value, dict):
        return False
    if not value:
        return True
    if set(value) != set(SIZE_IDS):
        return False
    for limits in value.values():
        if not isinstance(limits, dict) or set(limits) != {"min_kg", "max_kg"}:
            return False
        low, high = limits["min_kg"], limits["max_kg"]
        for bound in (low, high):
            if bound is not None and (
                type(bound) not in (int, float)
                or not 0 <= bound <= 99999.99
                or not isfinite(bound)
            ):
                return False
        if high == 0 or (low is not None and high is not None and low >= high):
            return False
    return True


def custom_reference(size, brand, limits):
    if not limits or size not in SIZE_IDS or not valid_limits(limits):
        return None
    return {
        **limits[size],
        "kind": "custom",
        "brand": brand,
        "sources": [],
        "checked_on": "",
    }
