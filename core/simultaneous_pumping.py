"""Rules for optional milk expression, independent of transport and storage."""

from math import isfinite


def validate_expression(feeding_type, feeding_method, side, method, amount_ml):
    if feeding_type != "breast milk" or feeding_method not in (
        "left breast",
        "right breast",
        "both breasts",
    ):
        raise ValueError("Milk expression requires breastfeeding.")
    if side not in ("left", "right"):
        raise ValueError("Choose the breast used for milk expression.")
    if feeding_method == f"{side} breast":
        raise ValueError("Choose the other breast for milk expression.")
    if method not in ("active", "passive"):
        raise ValueError("Choose active or passive milk expression.")
    if amount_ml is None or not isfinite(amount_ml) or amount_ml <= 0:
        raise ValueError("Enter a positive milk expression amount in mL.")


def expression_side(left, right):
    if left is not None and left > 0 and right == 0:
        return "left"
    if right is not None and right > 0 and left == 0:
        return "right"
    return ""
