"""Explicit allowlist of resources and existing form contracts."""

from dataclasses import dataclass
from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.utils.translation import gettext_lazy as _
from babybuddy import forms as account_forms
from babybuddy.models import access_expired
from core import forms, models
from core.tag_category_forms import TagCategoryForm
from core.incident_forms import IncidentForm, IncidentTypeForm
from core.bath_forms import BathForm
from careplans.models import CalendarEvent, MedicationTreatment
from careplans.forms import CalendarEventForm, MedicationTreatmentForm


@dataclass(frozen=True)
class Resource:
    kind: str
    model: type
    form: type
    group: str
    timestamp: str = ""
    search: tuple = ()


RESOURCES = (
    Resource("baths", models.Bath, BathForm, "activities", "time", ("notes",)),
    Resource(
        "incidents",
        models.Incident,
        IncidentForm,
        "incidents",
        "time",
        ("situation__name", "notes"),
    ),
    Resource(
        "incident-types",
        models.IncidentType,
        IncidentTypeForm,
        "incidents",
        "created_at",
        ("name",),
    ),
    Resource(
        "treatments",
        MedicationTreatment,
        MedicationTreatmentForm,
        "medication",
        "start",
        ("name", "instructions"),
    ),
    Resource(
        "events",
        CalendarEvent,
        CalendarEventForm,
        "calendar",
        "start",
        ("title", "location", "notes"),
    ),
    Resource("bmi", models.BMI, forms.BMIForm, "measurements", "date"),
    Resource(
        "head-circumference",
        models.HeadCircumference,
        forms.HeadCircumferenceForm,
        "measurements",
        "date",
    ),
    Resource("height", models.Height, forms.HeightForm, "measurements", "date"),
    Resource(
        "temperature", models.Temperature, forms.TemperatureForm, "measurements", "time"
    ),
    Resource("weight", models.Weight, forms.WeightForm, "measurements", "date"),
    Resource(
        "changes", models.DiaperChange, forms.DiaperChangeForm, "activities", "time"
    ),
    Resource("feedings", models.Feeding, forms.FeedingForm, "activities", "start"),
    Resource("pumping", models.Pumping, forms.PumpingForm, "activities", "start"),
    Resource("sleep", models.Sleep, forms.SleepForm, "activities", "start"),
    Resource(
        "tummy-times", models.TummyTime, forms.TummyTimeForm, "activities", "start"
    ),
    Resource("notes", models.Note, forms.NoteForm, "activities", "time", ("note",)),
    Resource("timers", models.Timer, forms.TimerForm, "timers", "start", ("name",)),
    Resource(
        "medication",
        models.Medication,
        forms.MedicationForm,
        "medication",
        "time",
        ("name", "notes"),
    ),
    Resource(
        "children",
        models.Child,
        forms.ChildForm,
        "children",
        "birth_date",
        ("first_name", "last_name"),
    ),
    Resource(
        "tag-categories",
        models.TagCategory,
        TagCategoryForm,
        "tags",
        "created_at",
        ("name",),
    ),
    Resource("tags", models.Tag, forms.TagAdminForm, "tags", "last_used", ("name",)),
    Resource(
        "users",
        get_user_model(),
        account_forms.UserUpdateForm,
        "administration",
        "date_joined",
        ("username", "first_name", "last_name", "email"),
    ),
)
GROUPS = (
    ("overview", _("Overview")),
    ("incidents", _("Incidents")),
    ("calendar", _("Calendar")),
    ("measurements", _("Measurements")),
    ("activities", _("Activities")),
    ("timers", _("Timers")),
    ("medication", _("Medications")),
    ("history", _("Activity history")),
    ("reports", _("Reports")),
    ("children", _("Children")),
)


def require_active(user):
    if not user.is_active or access_expired(user):
        raise PermissionDenied


def allowed(user, resource, action):
    if resource.kind == "incidents" and not (
        user.has_perm("core.view_child") and user.has_perm("core.view_incidenttype")
    ):
        return False
    if resource.kind in ("feedings", "pumping", "baths") and not user.has_perm(
        "core.view_child"
    ):
        return False
    if resource.kind == "users":
        return bool(
            user.is_staff
            and (action == "view" or user.has_perm(f"admin.{action}_user"))
        )
    if resource.model._meta.app_label == "careplans" and not user.has_perm(
        "core.view_child"
    ):
        return False
    return user.has_perm(
        f"{resource.model._meta.app_label}.{action}_{resource.model._meta.model_name}"
    )


def resolve(user, kind, action):
    require_active(user)
    resource = next((item for item in RESOURCES if item.kind == kind), None)
    if resource is None:
        raise ObjectDoesNotExist
    if not allowed(user, resource, action):
        raise PermissionDenied
    return resource


def catalog(user):
    require_active(user)
    return [
        {
            "kind": r.kind,
            "label": str(r.model._meta.verbose_name_plural),
            "group": r.group,
            **{
                f"can_{action}": allowed(user, r, action)
                for action in ("view", "add", "change", "delete")
            },
        }
        for r in RESOURCES
        if allowed(user, r, "view") or allowed(user, r, "add")
    ]
