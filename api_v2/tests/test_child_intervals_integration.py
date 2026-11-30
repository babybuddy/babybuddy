import json
from datetime import date
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from core.models import Child


class ChildIntervalsIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser("interval-test")
        self.client.force_login(self.user)
        self.child = Child.objects.create(
            first_name="Example", birth_date=date(2026, 1, 1)
        )
        self.path = f"/api/v2/workspace/resources/children/{self.child.pk}/"

    def save(self, **values):
        return self.client.post(
            self.path,
            {
                "values": json.dumps(
                    {"first_name": "Example", "birth_date": "2026-01-01", **values}
                )
            },
        )

    def test_profile_saves_target_interval_and_disabled_modes_and_dashboard_exposes_settings(
        self,
    ):
        for values, target, minutes in [
            ({"diaper_interval_mode": "target", "diaper_daily_target": 8}, 8, None),
            (
                {"diaper_interval_mode": "interval", "diaper_interval_minutes": 120},
                None,
                120,
            ),
            ({"diaper_interval_mode": "off"}, None, None),
        ]:
            response = self.save(feeding_interval_minutes=180, **values)
            self.assertEqual(response.status_code, 200, response.content)
            self.child.refresh_from_db()
            self.assertEqual(self.child.diaper_daily_target, target)
            self.assertEqual(self.child.diaper_interval_minutes, minutes)
            row = self.client.get("/api/v2/dashboard/").json()["children"][0]
            self.assertEqual(row["feeding_interval_minutes"], 180)
            self.assertEqual(row["diaper_daily_target"], target)
            self.assertEqual(row["diaper_interval_minutes"], minutes)

    def test_invalid_settings_are_atomic_and_unauthorized_updates_are_rejected(self):
        self.assertEqual(
            self.save(diaper_interval_mode="target", diaper_daily_target=8).status_code,
            200,
        )
        self.assertEqual(
            self.save(diaper_interval_mode="target", diaper_daily_target=0).status_code,
            422,
        )
        self.child.refresh_from_db()
        self.assertEqual(self.child.diaper_daily_target, 8)
        self.user.is_superuser = False
        self.user.save()
        self.assertEqual(self.save(diaper_interval_mode="off").status_code, 403)
        self.client.logout()
        self.assertEqual(self.save(diaper_interval_mode="off").status_code, 401)

    def test_database_rejects_nonpositive_and_conflicting_settings(self):
        for values in (
            {"feeding_interval_minutes": 0},
            {"diaper_interval_minutes": 0},
            {"diaper_daily_target": 0},
            {"diaper_daily_target": 8, "diaper_interval_minutes": 180},
        ):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Child.objects.filter(pk=self.child.pk).update(**values)
