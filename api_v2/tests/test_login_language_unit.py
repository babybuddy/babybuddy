"""Anonymous language selection validates configured choices and cookie options."""

import json
from unittest.mock import patch
from django.test import SimpleTestCase, RequestFactory, override_settings
from django.contrib.auth.models import AnonymousUser
from ninja.errors import HttpError
from api_v2.dashboard import select_language, LanguageInput


class LoginLanguageTests(SimpleTestCase):
    @override_settings(
        LANGUAGES=[("en-us", "English"), ("pt-br", "Portuguese")],
        LANGUAGE_COOKIE_AGE=31536000,
    )
    def test_selection_cookie_validation_and_authenticated_boundary(self):
        request = RequestFactory().post("/api/v2/session/language/")
        request.user = AnonymousUser()
        request._dont_enforce_csrf_checks = True
        with patch("babybuddy.app_releases.latest_version", return_value=None), patch(
            "api_v2.dashboard.get_token", return_value="csrf"
        ):
            response = select_language(request, LanguageInput(language="pt-br"))
        data = json.loads(response.content)
        self.assertEqual(data["language"], "pt-br")
        self.assertEqual(len(data["languages"]), 2)
        self.assertEqual(response.cookies["django_language"].value, "pt-br")
        self.assertEqual(response.cookies["django_language"]["max-age"], 31536000)
        self.assertIn("Que bom", data["messages"]["Welcome back"])
        with self.assertRaises(HttpError) as error:
            select_language(request, LanguageInput(language="invalid"))
        self.assertEqual(error.exception.status_code, 422)
        request.user = type("User", (), {"is_authenticated": True})()
        with self.assertRaises(HttpError) as error:
            select_language(request, LanguageInput(language="en-us"))
        self.assertEqual(error.exception.status_code, 403)
