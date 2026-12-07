"""Child profile persistence, authorization and forecast integration."""

import json
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.utils import timezone
from core.models import Child, Weight
from core.diaper_inventory_services import configure
from core.tests.test_diaper_brand_unit import payload


@override_settings(
    STORAGES={
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    }
)
class BrandIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "brand-test", password="test"
        )
        self.child = Child.objects.create(
            first_name="Preview", birth_date=date(2026, 1, 1)
        )
        self.other = Child.objects.create(
            first_name="Other", birth_date=date(2026, 1, 1)
        )
        self.path = f"/api/v2/workspace/resources/children/{self.child.pk}/"
        self.client.force_login(self.user)

    def save(self, data):
        return self.client.post(self.path, {"values": json.dumps(data)})

    def test_profile_save_isolation_legacy_reset_and_forecast(self):
        response = self.save(payload())
        self.assertEqual(response.status_code, 200, response.content)
        self.child.refresh_from_db()
        self.other.refresh_from_db()
        self.assertEqual(self.child.diaper_size_limits["size_03"]["max_kg"], 7.5)
        self.assertEqual(self.other.diaper_size_limits, {})
        fields = {f["name"]: f for f in self.client.get(self.path).json()["fields"]}
        self.assertEqual(fields["diaper_limit_mode"]["value"], "custom")
        self.assertEqual(fields["diaper_brand"]["value"], "Package reference")
        configure(self.user, self.child.pk, "size_03", 3)
        today = timezone.localdate()
        Weight.objects.create(
            child=self.child, date=today - timedelta(days=10), weight=6, unit="kg"
        )
        Weight.objects.create(child=self.child, date=today, weight=6.5, unit="kg")
        forecast = self.client.get(
            f"/api/v2/children/{self.child.pk}/diaper-inventory/"
        ).json()["size_forecast"]
        self.assertEqual(forecast["days_until_change"], 20)
        self.assertEqual(forecast["reference"]["kind"], "custom")
        old = {
            "first_name": "Updated",
            "birth_date": "2026-01-01",
            "diaper_interval_mode": "off",
        }
        self.assertEqual(self.save(old).status_code, 200)
        self.child.refresh_from_db()
        self.assertEqual(self.child.diaper_brand, "Package reference")
        self.assertEqual(self.save(payload(diaper_size_03_max_kg="1")).status_code, 422)
        self.child.refresh_from_db()
        self.assertEqual(self.child.diaper_size_limits["size_03"]["max_kg"], 7.5)
        self.assertEqual(
            self.save(payload(diaper_limit_mode="default")).status_code, 200
        )
        self.child.refresh_from_db()
        self.assertEqual(self.child.diaper_size_limits, {})
        forecast = self.client.get(
            f"/api/v2/children/{self.child.pk}/diaper-inventory/"
        ).json()["size_forecast"]
        self.assertEqual(forecast["days_until_change"], 10)
        self.assertEqual(forecast["reference"]["kind"], "average")

    def test_classic_profile_and_denied_write(self):
        url = f"/children/{self.child.slug}/edit/"
        page = self.client.get(url)
        self.assertContains(page, "diaper_size_07_max_kg")
        self.assertEqual(self.client.post(url, payload()).status_code, 302)
        self.child.refresh_from_db()
        self.assertEqual(self.child.diaper_brand, "Package reference")
        viewer = get_user_model().objects.create_user("viewer")
        viewer.user_permissions.add(Permission.objects.get(codename="view_child"))
        self.client.force_login(viewer)
        self.assertEqual(self.save(payload(diaper_brand="Denied")).status_code, 403)
        self.assertEqual(self.client.post(url, payload()).status_code, 403)
        self.child.refresh_from_db()
        self.assertEqual(self.child.diaper_brand, "Package reference")
        self.client.logout()
        self.assertIn(self.save(payload()).status_code, (401, 403))
