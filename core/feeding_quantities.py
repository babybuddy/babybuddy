"""Canonical feeding amounts: litres for volume and grams for weight."""

from math import isfinite

FACTORS = {
    "volume": {"ml": 0.001, "l": 1.0, "fl_oz": 0.0295735295625},
    "weight": {"g": 1.0, "kg": 1000.0, "oz": 28.349523125},
}
DEFAULTS = {"volume": "ml", "weight": "g"}
CANONICAL = {"volume": "l", "weight": "g"}
LABELS = {"ml": "mL", "l": "L", "fl_oz": "fl oz (US)", "g": "g", "kg": "kg", "oz": "oz"}


def convert(value, kind, source, target):
    if not isfinite(value) or value < 0:
        raise ValueError("Enter a finite, non-negative amount.")
    return value * FACTORS[kind][source] / FACTORS[kind][target]


def preferred_unit(user, kind):
    value = getattr(
        getattr(user, "settings", None), f"feeding_{kind}_unit", DEFAULTS[kind]
    )
    return value if value in FACTORS[kind] else DEFAULTS[kind]


METHODS = {
    "solid food": ("parent fed", "self fed"),
    "formula": ("bottle",),
    "fortified breast milk": ("bottle",),
    "breast milk": ("left breast", "right breast", "both breasts"),
}
