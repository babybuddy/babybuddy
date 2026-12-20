"""Session and read-only dashboard contracts for the Nuxt frontend."""

from typing import Literal

from babybuddy import app_releases

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone, translation
from django.utils.translation import gettext as _, get_language
from django.views.decorators.csrf import csrf_protect
from ninja import Router, Schema
from ninja.errors import HttpError
from pydantic import Field

from babybuddy.models import access_expired
from core.models import Child
from dashboard.read_model import dashboard_data
from dashboard.workspace.i18n import messages as workspace_messages

router = Router(tags=["Dashboard"])


class LoginInput(Schema):
    username: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=1, max_length=1024)


class LanguageOption(Schema):
    code: str
    label: str


class LanguageInput(Schema):
    language: str


class SessionOutput(Schema):
    android_version: str | None = None
    user_id: int | None = None
    offline_sync_version: int = 1
    care_events_supported: bool = True
    languages: list[LanguageOption] = []
    username: str | None
    csrf_token: str
    language: str
    time_zone: str
    sandbox: bool
    messages: dict[str, str]


class BreastfeedingOutput(Schema):
    feeding_id: int | None
    end: str | None
    side: Literal["left", "right"] | None


class ChildOutput(Schema):
    diaper_daily_target: int | None = None
    feeding_interval_minutes: int | None = None
    diaper_interval_minutes: int | None = None
    breastfeeding: BreastfeedingOutput | None = None
    id: int
    name: str
    birth_date: str
    picture: str | None
    slug: str


class DetailOutput(Schema):
    label: str
    value: str


class RecordOutput(Schema):
    id: str
    child_id: int
    kind: str
    label: str
    at: str
    duration_seconds: int
    notes: str
    tags: list[str]
    details: list[DetailOutput]
    edit_path: str | None


class CategoryOutput(Schema):
    kind: str
    label: str
    can_add: bool
    add_path: str


class LatestActivityOutput(Schema):
    child_id: int
    kind: str
    at: str


class DashboardOutput(Schema):
    latest_activities: list[LatestActivityOutput] = Field(default_factory=list)
    children: list[ChildOutput]
    records: list[RecordOutput]
    categories: list[CategoryOutput]
    total: int
    truncated: bool
    server_now: str


def messages():
    # Source strings are extracted by Django; only catalogs contain translations.
    return {
        "Daily timeline": _("Daily timeline"),
        "Intervals and moments throughout the day": _(
            "Intervals and moments throughout the day"
        ),
        "Weekly timeline": _("Weekly timeline"),
        "Discover patterns across the week": _("Discover patterns across the week"),
        "Activity clock": _("Activity clock"),
        "A full day, one ring per activity": _("A full day, one ring per activity"),
        "Daily time distribution": _("Daily time distribution"),
        "Every minute counted once": _("Every minute counted once"),
        "Simultaneous activities": _("Simultaneous activities"),
        "Unrecorded time": _("Unrecorded time"),
        "In progress": _("In progress"),
        "In this day": _("In this day"),
        "Total day": _("Total day"),
        "Previous week": _("Previous week"),
        "Next week": _("Next week"),
        "Select a child to view activity charts.": _(
            "Select a child to view activity charts."
        ),
        "Hover, focus or tap an activity for details.": _(
            "Hover, focus or tap an activity for details."
        ),
        "No timed activities on this day.": _("No timed activities on this day."),
        "This day has a clock change; durations use elapsed time.": _(
            "This day has a clock change; durations use elapsed time."
        ),
        "Records with invalid times were omitted.": _(
            "Records with invalid times were omitted."
        ),
        "Records without a time": _("Records without a time"),
        "Shown separately to avoid assigning an invented time.": _(
            "Shown separately to avoid assigning an invented time."
        ),
        "Theme": _("Theme"),
        "System theme": _("System theme"),
        "Light theme": _("Light theme"),
        "Dark theme": _("Dark theme"),
        "Choose a period of at most 31 days.": _("Choose a period of at most 31 days."),
        "Start": _("Start"),
        "End": _("End"),
        "Duration": _("Duration"),
        "Overview": _("Overview"),
        "Activity history": _("Activity history"),
        "Medications": _("Medications"),
        "Children": _("Children"),
        "Your daily care, in one place.": _("Your daily care, in one place."),
        "A little care. A lot of love.": _("A little care. A lot of love."),
        "Daily overview": _("Daily overview"),
        "All children": _("All children"),
        "New entry": _("New entry"),
        "View history": _("View history"),
        "Feedings": _("Feedings"),
        "Sleep": _("Sleep"),
        "Diaper changes": _("Diaper changes"),
        "Recorded activities": _("Recorded activities"),
        "in the selected day": _("in the selected day"),
        "Last 7 days": _("Last 7 days"),
        "Care at a glance": _("Care at a glance"),
        "Recent activity": _("Recent activity"),
        "Every little moment matters.": _("Every little moment matters."),
        "Activity": _("Activity"),
        "Date and time": _("Date and time"),
        "Details": _("Details"),
        "Notes": _("Notes"),
        "Search records": _("Search records"),
        "All activities": _("All activities"),
        "No records found": _("No records found"),
        "Try another day or filter.": _("Try another day or filter."),
        "No medication recorded": _("No medication recorded"),
        "Record administrations in the classic form.": _(
            "Record administrations in the classic form."
        ),
        "Record medication": _("Record medication"),
        "Open record": _("Open record"),
        "Local workspace": _("Local workspace"),
        "Independent test data": _("Independent test data"),
        "Classic interface": _("Classic interface"),
        "Refresh": _("Refresh"),
        "Sign out": _("Sign out"),
        "Sign in": _("Sign in"),
        "Username": _("Username"),
        "Password": _("Password"),
        "Welcome back": _("Welcome back"),
        "Sign in to follow your baby's routine.": _(
            "Sign in to follow your baby's routine."
        ),
        "Unable to load data. Please try again.": _(
            "Unable to load data. Please try again."
        ),
        "Unable to sign in. Check your credentials.": _(
            "Unable to sign in. Check your credentials."
        ),
        "Loading": _("Loading"),
        "Retry": _("Retry"),
        "Selected day": _("Selected day"),
        "Born on": _("Born on"),
        "days old": _("days old"),
        "Profile": _("Profile"),
        "Previous": _("Previous"),
        "Next": _("Next"),
        "Page": _("Page"),
        "No children yet": _("No children yet"),
        "Add a child": _("Add a child"),
        "More records are available in the classic interface.": _(
            "More records are available in the classic interface."
        ),
        "Menu": _("Menu"),
        "Close": _("Close"),
        "Care journal": _("Care journal"),
    }


@router.get("/session/", auth=None, response=SessionOutput)
def session(request):
    user = request.user
    return {
        "languages": [
            {"code": code.lower(), "label": str(label)}
            for code, label in settings.LANGUAGES
        ],
        "android_version": (
            None if user.is_authenticated else app_releases.latest_version()
        ),
        "username": user.get_username() if user.is_authenticated else None,
        "user_id": user.pk if user.is_authenticated else None,
        "csrf_token": get_token(request),
        "language": get_language() or "en",
        "time_zone": timezone.get_current_timezone_name(),
        "sandbox": getattr(settings, "LOCAL_SANDBOX", False),
        "messages": messages() | workspace_messages(),
    }


@router.post("/session/login/", auth=None, response=SessionOutput)
@csrf_protect
def sign_in(request, payload: LoginInput):
    user = authenticate(request, username=payload.username, password=payload.password)
    if user is None or not user.is_active or access_expired(user):
        raise HttpError(401, _("Unable to sign in. Check your credentials."))
    login(request, user)
    return JsonResponse(session(request))


@router.post("/session/logout/", response=SessionOutput)
def sign_out(request):
    logout(request)
    return session(request)


@router.get("/dashboard/", response=DashboardOutput)
def overview(request, child_id: int | None = None):
    try:
        return dashboard_data(request.user, child_id)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except Child.DoesNotExist:
        raise HttpError(404, _("Child not found."))


@router.post("/session/language/", auth=None, response=SessionOutput)
@csrf_protect
def select_language(request, payload: LanguageInput):
    if request.user.is_authenticated:
        raise HttpError(403, _("Permission denied."))
    if payload.language.lower() not in {
        code.lower() for code, _label in settings.LANGUAGES
    }:
        raise HttpError(422, _("Select a valid choice."))
    with translation.override(payload.language.lower()):
        response = JsonResponse(session(request))
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        payload.language.lower(),
        max_age=(
            settings.LANGUAGE_COOKIE_AGE
            if settings.LANGUAGE_COOKIE_AGE is not None
            else 31536000
        ),
        path=settings.LANGUAGE_COOKIE_PATH,
        domain=settings.LANGUAGE_COOKIE_DOMAIN,
        secure=settings.LANGUAGE_COOKIE_SECURE,
        httponly=settings.LANGUAGE_COOKIE_HTTPONLY,
        samesite=settings.LANGUAGE_COOKIE_SAMESITE,
    )
    return response
