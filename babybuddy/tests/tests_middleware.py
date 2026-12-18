from datetime import datetime, timezone as datetime_timezone

from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from babybuddy.middleware import UserTimezoneMiddleware
from core import models


class UserTimezoneMiddlewareTestCase(APITestCase):
    fixtures = ["tests.json"]

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="timezone-user", password="password", is_superuser=True
        )
        self.user.settings.timezone = "Europe/Helsinki"
        self.user.settings.save()
        self.token = Token.objects.create(user=self.user)
        self.sleep = models.Sleep.objects.create(
            child=models.Child.objects.first(),
            start=datetime(2026, 12, 16, 1, 53, 55, tzinfo=datetime_timezone.utc),
            end=datetime(2026, 12, 16, 3, 53, 55, tzinfo=datetime_timezone.utc),
            nap=False,
        )

    def tearDown(self):
        # A leaked activation must not pollute other tests.
        timezone.deactivate()

    def token_sleep_end(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.client.get(reverse("api:sleep-detail", args=[self.sleep.pk]))
        self.client.credentials()
        self.assertEqual(response.status_code, 200)
        return response.data["end"]

    def test_token_api_uses_user_timezone(self):
        # Token authentication runs inside the DRF view, after the
        # middleware, so the middleware alone never sees this user.
        self.assertEqual(self.token_sleep_end(), "2026-12-16T05:53:55+02:00")

    def test_token_api_ignores_timezone_leaked_from_previous_request(self):
        # Simulate a thread that previously served a browser session for a
        # user in another timezone.
        timezone.activate("America/New_York")
        self.assertEqual(self.token_sleep_end(), "2026-12-16T05:53:55+02:00")

    def test_timezone_does_not_leak_after_session_request(self):
        self.client.force_login(self.user)
        response = self.client.get("/children/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            timezone.get_current_timezone_name(),
            timezone.get_default_timezone_name(),
        )

    def test_timezone_does_not_leak_after_token_request(self):
        self.token_sleep_end()
        self.assertEqual(
            timezone.get_current_timezone_name(),
            timezone.get_default_timezone_name(),
        )

    def test_timezone_deactivated_when_view_raises(self):
        def get_response(request):
            self.assertEqual(timezone.get_current_timezone_name(), "Europe/Helsinki")
            raise RuntimeError("boom")

        request = RequestFactory().get("/")
        request.user = self.user
        with self.assertRaises(RuntimeError):
            UserTimezoneMiddleware(get_response)(request)
        self.assertEqual(
            timezone.get_current_timezone_name(),
            timezone.get_default_timezone_name(),
        )

    def test_invalid_user_timezone_leaves_default(self):
        self.user.settings.timezone = "Not/AZone"
        self.user.settings.save()

        def get_response(request):
            self.assertEqual(
                timezone.get_current_timezone_name(),
                timezone.get_default_timezone_name(),
            )
            return HttpResponse()

        request = RequestFactory().get("/")
        request.user = self.user
        UserTimezoneMiddleware(get_response)(request)
        self.assertEqual(
            timezone.get_current_timezone_name(),
            timezone.get_default_timezone_name(),
        )
