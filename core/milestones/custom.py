"""Custom catalog use cases and Django form presentation boundary."""

from django import forms
from django.db import transaction
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils.translation import gettext as _
from core.milestone_models import DevelopmentalMilestone, MilestoneAchievement
from dashboard.workspace.catalog import require_active
from dashboard.workspace.form_projection import project_form
from .catalog import CATALOG, SOURCES
from .domain import Milestone


class MilestoneForm(forms.ModelForm):
    class Meta:
        model = DevelopmentalMilestone
        fields = [
            "name",
            "description",
            "minimum_months",
            "maximum_months",
            "source_name",
            "source_url",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


def can_create(user):
    return all(
        user.has_perm(permission)
        for permission in (
            "core.view_child",
            "core.view_milestoneachievement",
            "core.view_developmentalmilestone",
            "core.add_developmentalmilestone",
        )
    )


def require_create(user):
    require_active(user)
    if not can_create(user):
        raise PermissionDenied


def form_fields(user):
    require_create(user)
    return {"fields": project_form(MilestoneForm())}


def create(user, values, seen_before=False, child_id=None, achieved_on=None):
    require_create(user)
    form = MilestoneForm(values)
    if not form.is_valid():
        raise ValidationError(dict(form.errors))
    child = None
    if seen_before:
        from .services import require_child, permissions, validate_observation_date

        if not child_id:
            raise ValidationError(
                {"child_id": _("Select a child to record an earlier observation.")}
            )
        child = require_child(user, child_id)
        if not permissions(user)["can_mark"]:
            raise PermissionDenied
        validate_observation_date(child, achieved_on)
    with transaction.atomic():
        row = form.save()
        code = "custom_" + str(row.pk)
        if child is not None:
            MilestoneAchievement.objects.create(
                child=child, code=code, achieved_on=achieved_on
            )
    return {"code": code}


def catalog_for(user):
    catalog = list(CATALOG)
    sources = dict(SOURCES)
    descriptions = {}
    if user.has_perm("core.view_developmentalmilestone"):
        for row in DevelopmentalMilestone.objects.all().order_by("name", "pk"):
            code = "custom_" + str(row.pk)
            catalog.append(
                Milestone(
                    code,
                    row.name,
                    code,
                    "guidance_band",
                    str(row.minimum_months),
                    str(row.maximum_months),
                )
            )
            sources[code] = {
                "name": row.source_name or _("Personal milestone"),
                "url": row.source_url,
            }
            descriptions[code] = row.description
    return catalog, sources, descriptions
