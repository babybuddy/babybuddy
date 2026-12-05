"""Canonical measurement conversion, independent of Django and persistence."""

from math import isfinite

UNITS = {
    "weight": {"kg": (1, 0), "g": (0.001, 0), "lb": (0.45359237, 0)},
    "length": {"cm": (1, 0), "in": (2.54, 0)},
    "temperature": {"C": (1, 273.15), "F": (5 / 9, 255.3722222222222), "K": (1, 0)},
}
CANONICAL = {"weight": "kg", "length": "cm", "temperature": "K"}
DEFAULTS = {"weight": "kg", "length": "cm", "temperature": "C"}
LABELS = {
    "C": "°C",
    "F": "°F",
    "K": "K",
    "kg": "kg",
    "g": "g",
    "lb": "lb",
    "cm": "cm",
    "in": "in",
}


def convert(value, source, target, quantity):
    if not isfinite(value):
        raise ValueError("Measurement must be finite.")
    source_scale, source_offset = UNITS[quantity][source]
    target_scale, target_offset = UNITS[quantity][target]
    return round(
        (value * source_scale + source_offset - target_offset) / target_scale, 10
    )
