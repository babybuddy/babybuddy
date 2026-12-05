"""Real CSRF, persistent language cookie and anonymous session contract."""

from django.test import TestCase, Client


class LoginLanguageIntegration(TestCase):
    def test_cookie_survives_reload_and_csrf_is_required(self):
        client = Client(enforce_csrf_checks=True)
        session = client.get("/api/v2/session/").json()
        url = "/api/v2/session/language/"
        self.assertEqual(
            client.post(
                url, {"language": "pt-br"}, content_type="application/json"
            ).status_code,
            403,
        )
        result = client.post(
            url,
            {"language": "pt-br"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=session["csrf_token"],
        )
        self.assertEqual(result.status_code, 200, result.content)
        self.assertEqual(
            client.get("/api/v2/session/", HTTP_ACCEPT_LANGUAGE="en-us").json()[
                "language"
            ],
            "pt-br",
        )
        result = client.post(
            url,
            {"language": "en-us"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=session["csrf_token"],
        )
        self.assertEqual(result.json()["messages"]["Welcome back"], "Welcome back")
        self.assertIsNone(result.json()["username"])
