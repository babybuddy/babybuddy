"""Persist an expression within the caller's feeding transaction."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils.translation import gettext as _
from core.simultaneous_pumping import expression_side, validate_expression


def require_permission(user, existing, enabled):
    operation = "change" if existing else "add"
    if existing and not enabled:
        operation = "delete"
    if user is None or not user.has_perms(
        ("core.view_pumping", f"core.{operation}_pumping")
    ):
        raise PermissionDenied


def validate_linked_pumping(row):
    if not row.feeding_id:
        return
    if row.child_id != row.feeding.child_id:
        raise ValidationError(_("Milk expression must belong to the same child."))
    if row.amount_unit != "ml":
        raise ValidationError(_("Associated milk expression must use mL."))
    try:
        validate_expression(
            row.feeding.type,
            row.feeding.method,
            expression_side(row.left_amount, row.right_amount),
            row.expression_method,
            row.amount,
        )
    except ValueError as error:
        raise ValidationError(_(str(error))) from error


def persist_expression(feeding, user, enabled, side, method, amount_ml):
    from core.models import Pumping

    row = Pumping.objects.select_for_update().filter(feeding=feeding).first()
    if not enabled and row is None:
        return
    require_permission(user, row is not None, enabled)
    if not enabled:
        row.delete()
        return
    if row is None:
        # A quantity observed at completion, not an inferred pumping duration.
        row = Pumping(feeding=feeding, start=feeding.end, end=feeding.end)
    row.child_id = feeding.child_id
    row.expression_method = method
    # Existing Pumping amounts have no canonical unit. Explicitly mark these
    # new records as mL; never reinterpret historical unlabelled amounts.
    row.amount_unit = "ml"
    row.amount = amount_ml
    row.left_amount = amount_ml if side == "left" else 0
    row.right_amount = amount_ml if side == "right" else 0
    row.full_clean()
    row.save()
