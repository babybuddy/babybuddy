import json

from django.test import TestCase
from django.test import Client as HttpClient
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import set_script_prefix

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

    def test_ingress_static_file_keeps_streaming_diagnostic(self):
        """
        A raster PNG passes the content gate, so the route guard is the sole
        determinant — a text/css asset would fail the gate independently.
        """
        # Isolate from any script prefix leaked by a prior ingress test (the
        # HomeAssistant middleware sets it and does not reset it).
        set_script_prefix("/")
        with self.assertLogs(level="ERROR") as logs:
            response = self.c.get(
                "/static/babybuddy/img/core/child-placeholder.png",
                headers={
                    "X-Hass-Source": "core.ingress",
                    "X-Ingress-Path": "/magic/sub/url",
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            response["Content-Type"].startswith("image/"),
            "static asset must be a raster image to pin the route guard",
        )
        self.assertTrue(
            any("StreamingHttpResponse is not" in message for message in logs.output),
            "WhiteNoise static assets must keep the streaming diagnostic",
        )
