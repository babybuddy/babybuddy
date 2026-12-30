# -*- coding: utf-8 -*-
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone


class BrowserTimezoneTestCase(TestCase):
    def setUp(self):
        self.addCleanup(timezone.deactivate)
        self.user = get_user_model().objects.create_user(
            username="tz", password="tz", is_superuser=True
        )
        self.client.force_login(self.user)

    def get_timezone(self, cookie=None, setting=""):
        self.user.settings.timezone = setting
        self.user.settings.save()
        self.client.cookies.pop("browser_timezone", None)
        if cookie is not None:
            self.client.cookies["browser_timezone"] = cookie
        page = self.client.get("/user/settings/")
        self.assertEqual(page.status_code, 200)
        return page.context["TIMEZONE"]

    def test_new_user_is_automatic(self):
        self.assertEqual(self.user.settings.timezone, "")

    def test_automatic_uses_browser_timezone(self):
        self.assertEqual(self.get_timezone("America/New_York"), "America/New_York")

    def test_explicit_setting_wins(self):
        for setting in ("Europe/Helsinki", "UTC"):
            with self.subTest(setting):
                self.assertEqual(
                    self.get_timezone("America/New_York", setting), setting
                )

    def test_automatic_without_cookie_uses_default(self):
        # A timezone left active by an earlier request must not be used.
        timezone.activate("Europe/Helsinki")
        self.assertEqual(self.get_timezone(), "UTC")

    def test_invalid_cookie_uses_default(self):
        for cookie in (
            "Not/AZone",
            "../../etc/passwd",
            "/etc/passwd",
            "America",
            "x" * 300,
        ):
            with self.subTest(cookie):
                self.assertEqual(self.get_timezone(cookie), "UTC")

    def test_automatic_can_be_saved(self):
        self.get_timezone(setting="Europe/Helsinki")
        page = self.client.post(
            "/user/settings/",
            data={
                "first_name": "T",
                "last_name": "Z",
                "email": "tz@example.com",
                "dashboard_refresh_rate": "",
                "language": "en-US",
                "timezone": "",
                "pagination_count": 25,
                "save_settings": "",
            },
            follow=True,
        )
        self.assertEqual(page.status_code, 200)
        self.user.settings.refresh_from_db()
        self.assertEqual(self.user.settings.timezone, "")
