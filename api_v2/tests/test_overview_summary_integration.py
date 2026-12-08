"""Daily overview contract against the real ORM and session middleware."""

from datetime import date, datetime, timezone
from uuid import uuid4
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from core.models import Child, Incident, IncidentType
from custom_activities.models import (
    ActivityCategory,
    ActivityDefinition,
    ActivityRevision,
    ActivityEntry,
)


class OverviewSummaryIntegrationTests(TestCase):
    def test_authorization_child_scope_dates_and_open_entries(self):
        child = Child.objects.create(first_name="Summary", birth_date=date(2026, 1, 1))
        other = Child.objects.create(first_name="Other", birth_date=date(2026, 1, 1))
        start = datetime(2026, 11, 30, 23, 30, tzinfo=timezone.utc)
        end = datetime(2026, 12, 1, 0, 30, tzinfo=timezone.utc)
        category = ActivityCategory.objects.create(name="Movement", name_key="movement")
        definition = ActivityDefinition.objects.create(
            category=category, name="Ball", name_key="ball"
        )
        revision = ActivityRevision.objects.create(
            definition=definition,
            number=1,
            category=category,
            name="Ball",
            category_name="Movement",
        )
        for target, ended in [(child, end), (child, None), (other, end)]:
            ActivityEntry.objects.create(
                child=target,
                revision=revision,
                request_id=uuid4(),
                started_at=start,
                ended_at=ended,
            )
            Incident.objects.create(
                child=target, situation=IncidentType.objects.first(), time=start
            )
        url = "/api/v2/overview/activity-summary/"
        params = {"day": "2026-12-01", "child_id": child.pk}
        self.assertEqual(self.client.get(url, params).status_code, 401)
        user = get_user_model().objects.create_user("summary-reader")
        self.client.force_login(user)
        self.assertEqual(self.client.get(url, params).status_code, 403)
        user.user_permissions.add(Permission.objects.get(codename="view_child"))
        self.assertEqual(
            self.client.get(url, params).json(), {"incidents": None, "activities": None}
        )
        user.user_permissions.add(
            Permission.objects.get(codename="view_incident"),
            Permission.objects.get(codename="view_activityentry"),
        )
        result = self.client.get(url, params)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            result.json()["activities"],
            {"completed": 0, "running": 1, "duration_seconds": 1800},
        )
        self.assertEqual(result.json()["incidents"]["count"], 0)
        params["day"] = "2026-11-30"
        result = self.client.get(url, params).json()
        self.assertEqual(result["incidents"]["count"], 2)
        self.assertEqual(result["activities"]["completed"], 1)
        self.assertEqual(result["activities"]["duration_seconds"], 1800)
        params.pop("child_id")
        self.assertEqual(self.client.get(url, params).json()["incidents"]["count"], 3)
        self.assertEqual(
            self.client.get(url, {**params, "child_id": 999999}).status_code, 404
        )
        self.assertEqual(self.client.get(url, {"day": "invalid"}).status_code, 422)
