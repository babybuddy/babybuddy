"""Framework-independent rules for breast-side recording."""

from math import isfinite

BREAST_METHODS = ("left breast", "right breast", "both breasts")


class SideError(ValueError):
    def __init__(self, field, message):
        self.field = field
        super().__init__(message)


def last_breast(method, side):
    side = side or None
    if side not in (None, "left", "right"):
        raise SideError("last_breast", "Choose left or right breast.")
    expected = {"left breast": "left", "right breast": "right"}.get(method)
    if expected:
        if side and side != expected:
            raise SideError(
                "last_breast", "The last breast must match the feeding method."
            )
        return expected
    if method != "both breasts" and side:
        raise SideError("last_breast", "The last breast only applies to breastfeeding.")
    return side


def pumping_total(amount, left, right):
    if left is None and right is None:
        return amount
    if left is None or right is None:
        raise SideError(
            "left_amount" if left is None else "right_amount",
            "Enter both breast amounts, using zero when needed.",
        )
    for field, value in (("left_amount", left), ("right_amount", right)):
        if not isfinite(value) or value < 0:
            raise SideError(field, "Enter a finite, non-negative amount.")
    total = left + right
    if not isfinite(total) or total <= 0:
        raise SideError(
            "left_amount", "The combined amount must be positive and finite."
        )
    return total
