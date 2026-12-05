"""Real ORM, authorization and Ninja serialization for activity reports."""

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


class ActivityReportIntegrationTests(TestCase):
    def test_reports_use_only_selected_child_and_authorized_completed_records(self):
        child = Child.objects.create(first_name="Report", birth_date=date(2026, 1, 1))
        other = Child.objects.create(first_name="Other", birth_date=date(2026, 1, 1))
        situation = IncidentType.objects.first()
        at = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
        Incident.objects.create(child=child, situation=situation, time=at)
        Incident.objects.create(child=other, situation=situation, time=at)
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
        for target, end in [(child, at), (child, None), (other, at)]:
            ActivityEntry.objects.create(
                child=target,
                revision=revision,
                request_id=uuid4(),
                started_at=at,
                ended_at=end,
            )
        user = get_user_model().objects.create_user("activity-reader")
        self.client.force_login(user)
        base = "/api/v2/reports/"
        self.assertEqual(
            self.client.get(
                base + "incidents-daily/", {"child_id": child.pk}
            ).status_code,
            403,
        )
        user.user_permissions.add(
            Permission.objects.get(codename="view_child"),
            Permission.objects.get(codename="view_incident"),
        )
        self.assertEqual(
            self.client.get(base).json(),
            [{"id": "incidents-daily", "label": "Daily incidents by situation"}],
        )
        result = self.client.get(base + "incidents-daily/", {"child_id": child.pk})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["data"][0]["y"], [1])
        self.assertEqual(
            self.client.get(
                base + "custom-activities-count/", {"child_id": child.pk}
            ).status_code,
            403,
        )
        user.user_permissions.add(Permission.objects.get(codename="view_activityentry"))
        result = self.client.get(
            base + "custom-activities-count/", {"child_id": child.pk}
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["data"][0]["y"], [1])
        result = self.client.get(
            base + "custom-activities-duration/", {"child_id": child.pk}
        )
        self.assertEqual(result.json()["data"][0]["y"], [0])
        self.assertEqual(
            self.client.get(
                base + "custom-activities-count/", {"child_id": 999999}
            ).status_code,
            404,
        )
