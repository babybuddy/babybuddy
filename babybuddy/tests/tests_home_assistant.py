import json

from django.test import TestCase
from django.test import Client as HttpClient
from django.contrib.auth import get_user_model
from django.core.management import call_command

from faker import Faker


class HomeAssistantMiddlewareTestCase(TestCase):
    """
    Tests are executed on the REST-API because that one constructs
    full absolute URLs. However, the middleware is part of the babybuddy
    so the test lives in here.
    """

    @classmethod
    def setUpClass(cls):
        super(HomeAssistantMiddlewareTestCase, cls).setUpClass()
        fake = Faker()
        call_command("migrate", verbosity=0)

        cls.c = HttpClient()

        fake_user = fake.simple_profile()
        cls.credentials = {
            "username": fake_user["username"],
            "password": fake.password(),
        }
        cls.user = get_user_model().objects.create_user(
            is_superuser=True, is_staff=True, **cls.credentials
        )

    def test_no_ingress_request(self):
        self.c.login(**self.credentials)

        response = self.c.get("/api/", headers={"Accept": "application/json"})
        json_response = json.loads(response.content)

        self.assertEqual(json_response["profile"], "http://testserver/api/profile")

    def test_ingress_request_no_x_ingress_path(self):
        self.c.login(**self.credentials)

        response = self.c.get(
            "/api/",
            headers={"Accept": "application/json", "X-Hass-Source": "core.ingress"},
        )
        json_response = json.loads(response.content)

        self.assertEqual(json_response["profile"], "http://testserver/api/profile")

    def test_ingress_request_with_x_ingress_path(self):
        self.c.login(**self.credentials)

        response = self.c.get(
            "/api/",
            headers={
                "Accept": "application/json",
                "X-Hass-Source": "core.ingress",
                "X-Ingress-Path": "/magic/sub/url",
            },
        )
        json_response = json.loads(response.content)

        self.assertEqual(
            json_response["profile"], "http://testserver/magic/sub/url/api/profile"
        )

    def test_ingress_html_preserves_response_cookies(self):
        """
        Ingress rewrites text/html; rebuilt HttpResponse must copy response.cookies
        so Set-Cookie (CSRF, session) is not dropped. Uses the real middleware stack
        (same as production) so behavior matches Client requests with ingress headers.
        """
        response = self.c.get(
            "/login/",
            headers={
                "X-Hass-Source": "core.ingress",
                "X-Ingress-Path": "/hassio/ingress/baby_buddy",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.get("Content-Type", ""))
        self.assertIn(
            "csrftoken",
            response.cookies,
            "Ingress HTML rewrite must preserve CSRF Set-Cookie",
        )

    def test_ingress_path_with_unsafe_characters_is_ignored(self):
        """
        X-Ingress-Path is written into HTML attributes and URLs, so a value
        containing characters outside a normal URL path must not be applied.
        """
        payload = '"><svg/onload=alert(1)>'
        response = self.c.get(
            "/login/",
            headers={
                "X-Hass-Source": "core.ingress",
                "X-Ingress-Path": payload,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(payload, response.content.decode())

        self.c.login(**self.credentials)
        response = self.c.get(
            "/api/",
            headers={
                "Accept": "application/json",
                "X-Hass-Source": "core.ingress",
                "X-Ingress-Path": payload,
            },
        )
        json_response = json.loads(response.content)
        self.assertEqual(json_response["profile"], "http://testserver/api/profile")
