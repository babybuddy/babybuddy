from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from babybuddy.activity_features import Feature
from babybuddy.models import SiteFeatures
from core.models import Child, Note, Sleep, Timer


class SiteFeatureControlsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.admin = user_model.objects.create_superuser("site-controls-admin")
        cls.logger = user_model.objects.create_user("logger")
        cls.logger.user_permissions.set(
            Permission.objects.filter(
                content_type__app_label="core",
                content_type__model="note",
            )
        )
        cls.staff = user_model.objects.create_user("staff", is_staff=True)
        cls.child = Child.objects.create(
            first_name="Dev", last_name="Test", birth_date=date(2024, 1, 1)
        )
        cls.note = Note.objects.create(child=cls.child, note="Existing note")
        cls.settings_url = reverse("babybuddy:site-features")

    def setUp(self):
        self.client.force_login(self.admin)

    def set_disabled(self, *features):
        response = self.client.post(self.settings_url, {"disabled_features": features})
        self.assertRedirects(response, self.settings_url, fetch_redirect_response=False)

    def api_client(self, user):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {user.settings.api_key().key}")
        return client

    def test_default_enabled_and_only_superusers_can_change_controls(self):
        self.assertContains(
            self.client.get(reverse("babybuddy:site_settings")), self.settings_url
        )
        response = self.client.get(self.settings_url)
        self.assertEqual(response.context["form"]["disabled_features"].value(), [])
        self.assertEqual(
            {
                value
                for value, _ in response.context["form"]
                .fields["disabled_features"]
                .choices
            },
            set(Feature.values),
        )
        self.assertContains(
            self.client.get(reverse("core:note-list")), reverse("core:note-add")
        )
        for user in (self.staff, self.logger):
            with self.subTest(user=user):
                self.client.force_login(user)
                self.assertEqual(self.client.get(self.settings_url).status_code, 403)
                self.assertEqual(
                    self.client.post(
                        self.settings_url, {"disabled_features": [Feature.NOTE]}
                    ).status_code,
                    403,
                )
        self.assertFalse(SiteFeatures.objects.exists())

    def test_invalid_feature_cannot_replace_saved_selection(self):
        self.set_disabled(Feature.NOTE, Feature.NOTE)
        response = self.client.post(
            self.settings_url, {"disabled_features": ["unknown-feature"]}
        )
        self.assertEqual(
            response.context["form"].errors.as_data()["disabled_features"][0].code,
            "invalid_choice",
        )
        self.assertEqual(SiteFeatures.objects.get().disabled_features, [Feature.NOTE])

    def test_disabled_feature_is_read_only_and_can_be_reenabled(self):
        add = reverse("core:note-add")
        update = reverse("core:note-update", args=[self.note.pk])
        delete = reverse("core:note-delete", args=[self.note.pk])
        self.set_disabled(Feature.NOTE)

        listing = self.client.get(reverse("core:note-list"))
        self.assertContains(listing, self.note.note)
        for path in (add, update, delete):
            self.assertNotContains(listing, f'href="{path}"')
            self.assertEqual(self.client.get(path).status_code, 403)
            self.assertEqual(self.client.post(path).status_code, 403)
        timeline = self.client.get(reverse("core:timeline"), follow=True)
        self.assertContains(timeline, self.note.note)
        self.assertNotContains(timeline, f'href="{update}"')
        self.assertEqual(self.client.get(reverse("core:sleep-add")).status_code, 200)

        url = reverse("api:note-list")
        detail = reverse("api:note-detail", args=[self.note.pk])
        payload = {"child": self.child.pk, "note": "New note", "time": timezone.now()}
        for user in (self.admin, self.logger):
            with self.subTest(user=user):
                api = self.api_client(user)
                self.assertEqual(api.get(url).data["count"], 1)
                self.assertEqual(api.get(detail).data["note"], self.note.note)
                for response in (
                    api.post(url, payload),
                    api.patch(detail, {"note": "Changed"}),
                    api.delete(detail),
                ):
                    self.assertEqual(response.status_code, 403)
                    self.assertEqual(response.data["detail"].code, "feature_disabled")
        self.note.refresh_from_db()
        self.assertEqual(self.note.note, "Existing note")

        self.set_disabled()
        self.assertContains(self.client.get(reverse("core:note-list")), add)
        self.assertEqual(
            self.api_client(self.logger).post(url, payload).status_code, 201
        )

    def test_django_admin_disables_edits_deletes_and_imports(self):
        self.set_disabled(Feature.NOTE)
        change = reverse("admin:core_note_change", args=[self.note.pk])
        self.assertContains(self.client.get(change), self.note.note)
        self.assertEqual(self.client.post(change, {"note": "Changed"}).status_code, 403)
        for name, args in (
            ("admin:core_note_add", []),
            ("admin:core_note_delete", [self.note.pk]),
            ("admin:core_note_import", []),
            ("admin:core_note_process_import", []),
        ):
            with self.subTest(name=name):
                self.assertEqual(
                    self.client.post(reverse(name, args=args)).status_code, 403
                )

    def test_disabled_features_disappear_from_dashboard_menus_and_reports(self):
        end = timezone.now()
        Sleep.objects.create(
            child=self.child,
            start=end - timedelta(hours=1),
            end=end,
            nap=True,
            notes="Existing nap",
        )
        dashboard = reverse("dashboard:dashboard-child", args=[self.child.slug])
        reports = reverse("reports:report-list", args=[self.child.slug])
        sleep_report = reverse(
            "reports:report-sleep-pattern-child", args=[self.child.slug]
        )
        sleep_list = reverse("core:sleep-list")
        self.assertContains(self.client.get(dashboard), "Average nap duration")
        self.assertContains(self.client.get(reports), sleep_report)

        self.set_disabled(
            Feature.BMI,
            Feature.HEAD_CIRCUMFERENCE,
            Feature.HEIGHT,
            Feature.NOTE,
            Feature.SLEEP,
            Feature.TEMPERATURE,
            Feature.TIMER,
            Feature.WEIGHT,
        )
        page = self.client.get(dashboard)
        for removed in (
            'id="nav-measurements-menu-link"',
            'id="nav-timer-menu-link"',
            f'href="{sleep_list}"',
            f'href="{reverse("core:note-list")}"',
            "Last Sleep",
            "Recent Notes",
            "Average nap duration",
        ):
            with self.subTest(removed=removed):
                self.assertNotContains(page, removed)
        self.assertContains(page, "Last Feeding")
        self.assertContains(page, 'id="nav-activity-menu-link"')
        self.assertNotContains(self.client.get(reports), sleep_report)
        self.assertContains(self.client.get(sleep_list), "Existing nap")

        self.set_disabled(*Feature.values)
        page = self.client.get(dashboard)
        self.assertNotContains(page, 'id="nav-activity-menu-link"')
        self.assertNotContains(page, 'id="nav-quick-add-link"')

    def test_disabled_timer_cannot_be_started_restarted_or_consumed(self):
        timer = Timer.objects.create(
            child=self.child,
            user=self.admin,
            start=timezone.now() - timedelta(minutes=5),
        )
        self.set_disabled(Feature.TIMER)
        quick_add = reverse("core:timer-add-quick")
        self.assertEqual(
            self.client.post(quick_add, {"child": self.child.pk}).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                reverse("core:timer-restart", args=[timer.pk])
            ).status_code,
            403,
        )
        page = self.client.get(reverse("core:timer-detail", args=[timer.pk]))
        self.assertNotContains(page, 'id="timer-entry-actions"')
        self.assertNotContains(page, quick_add)
        sleep_add = reverse("core:sleep-add")
        self.assertEqual(
            self.client.post(f"{sleep_add}?timer={timer.pk}").status_code, 403
        )

        api = self.api_client(self.admin)
        self.assertEqual(
            api.patch(reverse("api:timer-restart", args=[timer.pk])).status_code, 403
        )
        response = api.post(reverse("api:sleep-list"), {"timer": timer.pk})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["detail"].code, "feature_disabled")
        self.assertTrue(Timer.objects.filter(pk=timer.pk).exists())
        self.assertFalse(Sleep.objects.exists())
