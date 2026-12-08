"""Permission-aware, untruncated breastfeeding summaries and localized details."""

from django.utils import formats
from django.utils.translation import gettext as _
from core.breast_side import BREAST_METHODS, last_breast
from core.models import Feeding


def latest_breast(user, child_id):
    if not user.has_perm("core.view_feeding"):
        return None
    row = (
        Feeding.objects.filter(child_id=child_id, method__in=BREAST_METHODS)
        .order_by("-end", "-pk")
        .first()
    )
    if row is None:
        return {"feeding_id": None, "end": None, "side": None}
    return {
        "feeding_id": row.pk,
        "end": row.end.isoformat(),
        "side": last_breast(row.method, row.last_breast),
    }


def side_details(instance):
    if (
        getattr(instance, "model_name", None) == "feeding"
        and instance.method in BREAST_METHODS
    ):
        side = last_breast(instance.method, instance.last_breast)
        return [
            {
                "label": str(_("Last breast")),
                "value": str(
                    {"left": _("Left breast"), "right": _("Right breast")}.get(
                        side, _("Unknown")
                    )
                ),
            }
        ]
    if getattr(instance, "model_name", None) == "pumping":
        return [
            {
                "label": str(label),
                "value": (
                    str(_("Unknown")) if value is None else formats.number_format(value)
                ),
            }
            for label, value in (
                (_("Left breast amount"), instance.left_amount),
                (_("Right breast amount"), instance.right_amount),
            )
        ]
    return []
