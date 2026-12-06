from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from babybuddy.features import Feature
from babybuddy.models import Settings
from core.models import Child, Medication, Timer


class FeatureVisibilityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.first = get_user_model().objects.create_superuser("first")
        cls.second = get_user_model().objects.create_superuser("second")
        cls.child = Child.objects.create(
            first_name="Test", last_name="Child", birth_date=timezone.localdate()
        )
        cls.medication = Medication.objects.create(
            child=cls.child, name="Test medication", time=timezone.now()
        )
        cls.timer = Timer.objects.create(user=cls.first, child=cls.child)

    def test_preferences_apply_to_each_account(self):
        hidden = [Feature.TIMER, Feature.MEDICATION, Feature.TUMMY_TIME]
        dashboard = reverse("dashboard:dashboard-child", args=[self.child.slug])
        timeline = reverse("core:child", args=[self.child.slug])
        reports = reverse("reports:report-list", args=[self.child.slug])
        medication_list = reverse("core:medication-list")
        medication_add = reverse("core:medication-add")
        tummy_time_add = reverse("core:tummytime-add")
        timer_quick = reverse("core:timer-add-quick")
        timer_list = reverse("core:timer-list")
        self.client.force_login(self.first)
        self.assertEqual(self.first.settings.hidden_features, [])
        page = self.client.get(dashboard)
        for link in (
            medication_list,
            medication_add,
            tummy_time_add,
            timer_quick,
            timer_list,
        ):
            self.assertContains(page, link)
        self.assertContains(page, "Last Medication")
        self.assertContains(self.client.get(timeline), "Test medication")

        settings_url = reverse("babybuddy:user-settings")
        page = self.client.get(settings_url)
        self.assertContains(page, 'name="hidden_features"')
        form_settings = page.context["form_settings"]
        data = {
            field.name: field.value()
            for field in form_settings
            if field.value() is not None
        }
        data.update(
            dashboard_refresh_rate="0:01:00",
            hidden_features=hidden,
            next=settings_url,
        )
        self.assertEqual(self.client.post(settings_url, data).status_code, 302)
        self.first.settings.refresh_from_db()
        self.assertEqual(set(self.first.settings.hidden_features), set(hidden))

        page = self.client.get(dashboard)
        for link in (
            medication_list,
            medication_add,
            tummy_time_add,
            timer_quick,
            timer_list,
        ):
            self.assertNotContains(page, f'"{link}"')
        self.assertNotContains(page, "Last Medication")
        self.assertContains(page, reverse("core:feeding-add"))
        self.assertNotContains(self.client.get(timeline), "Test medication")
        self.assertNotContains(self.client.get(reports), "Medication Frequency")
        timer = self.client.get(reverse("core:timer-detail", args=[self.timer.pk]))
        self.assertNotContains(timer, tummy_time_add)
        self.assertEqual(self.client.get(medication_list).status_code, 200)
        self.assertEqual(
            self.client.get(reverse("api:medication-list")).data["count"], 1
        )

        self.client.force_login(self.second)
        self.assertContains(self.client.get(dashboard), "Last Medication")
        self.assertContains(self.client.get(timeline), "Test medication")
        self.assertContains(self.client.get(reports), "Medication Frequency")

        self.client.force_login(self.first)
        self.assertEqual(
            self.client.post(settings_url, {**data, "hidden_features": []}).status_code,
            302,
        )
        self.assertContains(self.client.get(dashboard), "Last Medication")

    def test_rejects_unknown_feature_ids(self):
        self.client.force_login(self.first)
        settings_url = reverse("babybuddy:user-settings")
        response = self.client.post(
            settings_url,
            {
                "language": "en-US",
                "timezone": self.first.settings.timezone,
                "pagination_count": 25,
                "hidden_features": ["unknown-feature"],
            },
        )
        self.assertIn("hidden_features", response.context["form_settings"].errors)
        self.first.settings.refresh_from_db()
        self.assertEqual(self.first.settings.hidden_features, [])
        for invalid in ("timer", ["unknown-feature"], [{"id": "timer"}]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValidationError):
                    Settings._meta.get_field("hidden_features").run_validators(invalid)
