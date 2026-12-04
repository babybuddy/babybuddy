"""Permission-checked report queries, reusing the classic graph calculations."""

import json
from datetime import datetime
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from core import models
from babybuddy.models import access_expired
from . import graphs, insights, activity_events, milestones
from custom_activities.models import ActivityEntry
from .references import head_reference
from core.measurement_forms import preferred_unit
from .catalog import REPORTS
from .medication_care import report_medications
from .event_history import intervals, pattern
from .feeding_summary_queries import feeding_summary
from .bmi_reference import add_reference
from .care_analysis_queries import growth_insight
from .bmi_care_insights import bmi_insight


def allowed(user, report):
    return (
        user.is_active
        and not access_expired(user)
        and user.has_perms(
            ("core.view_child", f"{report.app}.view_{report.model.lower()}")
        )
    )


def report_catalog(user):
    if (
        not user.is_active
        or access_expired(user)
        or not user.has_perm("core.view_child")
    ):
        raise PermissionDenied
    return [
        dict(id=key, label=str(report.label))
        for key, report in REPORTS.items()
        if allowed(user, report) and report.sex is None
    ]


def report_data(user, child_id, report_id, reference="auto", grouping="type"):
    report = REPORTS[report_id]
    if not allowed(user, report):
        raise PermissionDenied
    if report_id == "milestones-achieved":
        return milestones.report(user, child_id)
    if report_id == "feeding-foods":
        return dict(data=[], layout={}, feeding_summary=feeding_summary(user, child_id))
    child = models.Child.objects.get(pk=child_id)
    if report.app == "custom_activities":
        records = (
            ActivityEntry.objects.filter(child=child, ended_at__isnull=False)
            .select_related("revision")
            .order_by("started_at", "pk")
        )
        return activity_events.custom_activities(
            records, duration=report_id.endswith("duration")
        )
    instances = getattr(models, report.model).objects.filter(child=child)
    if report.model == "Incident":
        return activity_events.incidents(
            instances.select_related("situation").order_by("time", "pk")
        )
    if report_id == "diaper-amounts":
        instances = instances.filter(amount__gt=0)
    if report_id in ("feeding-pattern", "sleep-pattern", "sleep-totals"):
        instances = instances.order_by("start")
    if report.model in ("Weight", "Height", "HeadCircumference"):
        profile_sex = getattr(child, "sex", "")
        sex = report.sex or (profile_sex if reference == "auto" else reference)
        sex = sex if sex in ("boy", "girl") else None
        references = []
        field = {
            "Weight": "weight",
            "Height": "height",
            "HeadCircumference": "head_circumference",
        }[report.model]
        if sex:
            if report.model == "HeadCircumference":
                references = head_reference(sex)
            else:
                references = [
                    {
                        "age": row.age_in_days.days,
                        **{
                            f"P{p}": getattr(row, f"p{p}_{field}")
                            for p in (3, 15, 50, 85, 97)
                        },
                    }
                    for row in getattr(models, report.model + "Percentile")
                    .objects.filter(sex=sex)
                    .order_by("age_in_days")
                ]
        result = insights.growth(
            list(instances),
            field,
            getattr(models, report.model)._meta.verbose_name,
            child,
            references,
            preferred_unit(user, "weight" if field == "weight" else "length"),
        )
        if field in ("weight", "height"):
            result["insights"] = [
                growth_insight(user, child, field, timezone.localdate())
            ]
        result["reference_sex"] = sex or ""
        result["reference_missing"] = reference == "auto" and not sex
        return result
    if report_id in ("feeding-intervals", "diaper-lifetimes"):
        return intervals(instances, feeding=report_id == "feeding-intervals")
    if report_id in ("feeding-pattern", "sleep-pattern"):
        return pattern(instances, feeding=report_id == "feeding-pattern")
    if report.model == "Medication":
        return report_medications(user, instances)
    if report_id == "temperature":
        return insights.temperature(instances, preferred_unit(user, "temperature"))
    if report_id == "bmi":
        can_calculate = user.has_perms(("core.view_weight", "core.view_height"))
        result = insights.bmi(
            instances,
            models.Weight.objects.filter(child=child) if can_calculate else [],
            models.Height.objects.filter(child=child) if can_calculate else [],
        )
        if can_calculate:
            result["insights"] = [bmi_insight(user, child, timezone.localdate())]
        return add_reference(result, child, reference)
    if report_id == "pumping-duration":
        return insights.pumping_duration(instances)
    if report_id == "feeding-amounts":
        from reports.feeding_units import feeding_amounts

        return feeding_amounts(
            instances, occurrence=grouping == "occurrence", user=user
        )
    if instances.count() < 1:
        return dict(data=[], layout={})
    args = [instances]
    figure = getattr(graphs, report.graph)(*args, as_figure=True)
    if isinstance(figure, tuple):
        return dict(data=[], layout={})
    for trace in figure.data:
        if trace.x is not None:
            trace.x = [
                (
                    timezone.localtime(value).replace(tzinfo=None)
                    if isinstance(value, datetime) and timezone.is_aware(value)
                    else value
                )
                for value in trace.x
            ]
    result = json.loads(figure.to_json())
    result["layout"].pop("template", None)
    return dict(data=result["data"], layout=result["layout"])
