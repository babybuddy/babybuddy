"""Permission-aware expression details, separate from feeding intake."""

from django.utils import formats
from django.utils.translation import gettext as _
from core.simultaneous_pumping import expression_side


def expression_details(instance, user):
    kind = getattr(instance, "model_name", "")
    row = instance
    if kind == "feeding":
        if user is None or not user.has_perm("core.view_pumping"):
            return []
        row = getattr(instance, "milk_expression", None)
    if row is None or kind not in ("feeding", "pumping"):
        return []
    if not row.expression_method:
        return []
    side = expression_side(row.left_amount, row.right_amount)
    labels = {"left": _("Left breast"), "right": _("Right breast")}
    method = {"active": _("Active expression"), "passive": _("Passive expression")}[
        row.expression_method
    ]
    return [
        {"label": str(_("Expression method")), "value": str(method)},
        {
            "label": str(_("Expression breast")),
            "value": str(labels.get(side, _("Unknown"))),
        },
        {
            "label": str(
                _("Expressed milk (mL)") if row.amount_unit == "ml" else _("Amount")
            ),
            "value": formats.number_format(row.amount),
        },
    ]
