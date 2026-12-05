from datetime import date, datetime, timezone

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.utils import timezone as django_timezone
from zoneinfo import ZoneInfo

from core.models import Child, Feeding, Timer, Weight


class ActivityChartsIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "chart-user", password="test"
        )
        self.child = Child.objects.create(
            first_name="Baby", birth_date=date(2026, 1, 1)
        )
        self.url = f"/api/v2/activity-charts/?child_id={self.child.pk}&start_date=2026-11-29&end_date=2026-11-29"

    def test_auth_validation_and_model_permissions(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        reader = get_user_model().objects.create_user("chart-reader")
        self.client.force_login(reader)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        reader.user_permissions.add(Permission.objects.get(codename="view_child"))
        self.assertEqual(self.client.get(self.url).json()["activities"], [])
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.get(
                self.url.replace("end_date=2026-11-29", "end_date=2027-01-01")
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.get(
                self.url.replace("child_id=1", "child_id=99999")
            ).status_code,
            404,
        )

    def test_full_period_includes_cross_midnight_and_active_timers(self):
        Feeding.objects.bulk_create(
            [
                Feeding(
                    child=self.child,
                    start=datetime(2026, 11, 29, 2, tzinfo=timezone.utc),
                    end=datetime(2026, 11, 29, 4, tzinfo=timezone.utc),
                    type="breast milk",
                    method="bottle",
                )
                for _ in range(501)
            ]
        )
        timer = Timer.objects.create(
            child=self.child,
            user=self.user,
            start=datetime(2026, 11, 28, 12, tzinfo=timezone.utc),
        )
        Timer.objects.create(user=self.user)
        Weight.objects.create(child=self.child, date=date(2026, 11, 29), weight=4)
        self.client.force_login(self.user)
        self.user.settings.timezone = "America/Sao_Paulo"
        self.user.settings.save()
        with django_timezone.override(ZoneInfo("America/Sao_Paulo")):
            response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        rows = response.json()["activities"]
        self.assertEqual(len(rows), 503)
        self.assertTrue(
            next(row for row in rows if row["id"] == f"timers:{timer.pk}")["ongoing"]
        )
        self.assertIsNone(
            next(row for row in rows if row["kind"] == "weight")["start_at"]
        )
