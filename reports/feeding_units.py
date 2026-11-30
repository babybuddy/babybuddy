"""Charts with independent axes for recorded feeding units."""

from collections import defaultdict
from django.utils import timezone, formats
from django.utils.translation import gettext as _
from core.breast_side import BREAST_METHODS
from core.feeding_quantities import CANONICAL, LABELS, convert, preferred_unit


def feeding_amounts(records, occurrence=False, user=None):
    groups = defaultdict(lambda: defaultdict(float))
    counts = defaultdict(int)
    labels = {}
    order = {}
    for row in sorted(records, key=lambda item: (item.end, item.pk)):
        day = timezone.localtime(row.end).date().isoformat()
        counts[day] += 1
        if row.method in BREAST_METHODS:
            continue
        portions = (
            list(row.food_portions.select_related("food"))
            if getattr(row, "type", "") == "solid food"
            and hasattr(row, "food_portions")
            else []
        )
        for item in portions or [row]:
            if item.amount is None:
                continue
            kind = item.amount_kind
            target = preferred_unit(user, kind) if kind else ""
            unit = LABELS[target] if kind else str(_("Unit not specified"))
            amount = (
                convert(item.amount, kind, CANONICAL[kind], target)
                if kind
                else item.amount
            )
            description = item.food.name if portions else str(row.get_type_display())
            label = (
                _("Feeding %(number)s") % {"number": formats.number_format(counts[day])}
                if occurrence
                else description
            )
            groups[(unit, label)][day] += amount
            labels[(unit, label)] = description
            order[(unit, label)] = counts[day] if occurrence else label
    units = sorted({unit for unit, label in groups})
    data, layout = [], {
        "title": {"text": str(_("Feeding amounts"))},
        "barmode": "group",
    }
    for index, unit in enumerate(units, 1):
        suffix = str(index) if index > 1 else ""
        layout[f"xaxis{suffix}"] = {
            "anchor": f"y{suffix}",
            "title": {"text": str(_("Date"))},
        }
        layout[f"yaxis{suffix}"] = {
            "anchor": f"x{suffix}",
            "title": {"text": str(unit)},
            "domain": [(index - 1) / len(units), (index - 0.12) / len(units)],
        }
        for (group_unit, label), points in sorted(
            groups.items(), key=lambda item: order[item[0]]
        ):
            if group_unit != unit:
                continue
            data.append(
                {
                    "type": "bar",
                    "name": f"{label} ({unit})",
                    "x": list(points),
                    "y": list(points.values()),
                    "hovertext": [labels[(group_unit, label)]] * len(points),
                    "xaxis": f"x{suffix}",
                    "yaxis": f"y{suffix}",
                }
            )
    return {"data": data, "layout": layout}
