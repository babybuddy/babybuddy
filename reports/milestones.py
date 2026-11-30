"""Authorized achievement history shared by charts and PDF snapshots."""

from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _
from core.models import MilestoneAchievement
from core.milestones.services import require_child
from core.milestones.custom import catalog_for
from core.milestones.domain import age_date
from .insights import figure


def achievements(user, child_id, start=None, end=None):
    child = require_child(user, child_id)
    catalog, sources, _descriptions = catalog_for(user)
    definitions = {item.code: item for item in catalog}
    rows = MilestoneAchievement.objects.filter(
        child=child, achieved_on__lte=end or timezone.localdate()
    )
    if start is not None:
        rows = rows.filter(achieved_on__gte=start)
    result = []
    for row in rows.order_by("achieved_on", "code"):
        item = definitions.get(row.code)
        if item is None:
            continue
        expected = age_date(child.birth_date, item.maximum)
        source = str(sources[item.source]["name"])
        detail = _("%(milestone)s. Source: %(source)s. Expected by: %(date)s.") % {
            "milestone": str(item.text),
            "source": source,
            "date": date_format(expected, "SHORT_DATE_FORMAT"),
        }
        result.append(
            {
                "code": row.code,
                "text": str(item.text),
                "source": source,
                "day": row.achieved_on.isoformat(),
                "detail": detail,
                "expected_on": expected.isoformat(),
            }
        )
    return result


def report(user, child_id):
    rows = achievements(user, child_id)
    result = figure(
        (
            [
                {
                    "type": "bar",
                    "name": _("Achieved milestones"),
                    "x": [row["day"] for row in rows],
                    "y": [1 for row in rows],
                    "text": [row["detail"] for row in rows],
                }
            ]
            if rows
            else []
        ),
        _("Recorded developmental achievements"),
        _("Achieved milestones"),
    )
    result["milestones"] = rows
    return result


def append_snapshot(user, child, start, end, result, permissions):
    if not user.has_perm("core.view_milestoneachievement"):
        return
    rows = achievements(user, child.pk, start, end)
    for row in rows:
        result["records"].append(
            {
                "kind": "Developmental milestones",
                "day": row["day"],
                "hour": 0,
                "value": None,
                "unit": "",
                "detail": row["detail"],
            }
        )
    if rows:
        permissions.append("core.view_milestoneachievement")
        if any(row["code"].startswith("custom_") for row in rows):
            permissions.append("core.view_developmentalmilestone")
