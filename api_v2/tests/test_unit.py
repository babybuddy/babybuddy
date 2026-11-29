from unittest.mock import Mock

from django.http import HttpRequest
from django.test import SimpleTestCase
from ninja.security import django_auth
from ninja.testing import TestClient
from pydantic import ValidationError

from api_v2.api import api
from api_v2.health import HealthResponse, health
from babybuddy.urls import urlpatterns


class HealthUnitTests(SimpleTestCase):
    def test_health_returns_only_liveness_status(self):
        request = Mock(spec=HttpRequest)

        response = health(request)

        self.assertEqual(response.model_dump(), {"status": "ok"})
        self.assertEqual(request.mock_calls, [])

    def test_health_accepts_anonymous_requests(self):
        response = TestClient(api).get("/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_rejects_writes(self):
        client = TestClient(api)
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(client, method)("/health/")
                self.assertEqual(response.status_code, 405)

    def test_response_requires_the_documented_status(self):
        for payload in ({}, {"status": "unknown"}, {"status": None}):
            with self.subTest(payload=payload):
                with self.assertRaises(ValidationError):
                    HealthResponse(**payload)


class APIConfigurationUnitTests(SimpleTestCase):
    def test_new_api_has_its_own_version_and_namespace(self):
        self.assertEqual(api.version, "2.0.0")
        self.assertEqual(api.urls_namespace, "api-v2")

    def test_new_endpoints_require_session_authentication_by_default(self):
        self.assertIn(django_auth, api.auth)

    def test_api_mounts_are_separate_and_new_prefix_has_priority(self):
        mounts = {route.namespace: route for route in urlpatterns}

        self.assertEqual(str(mounts["api-v2"].pattern), "api/v2/")
        self.assertEqual(str(mounts["api"].pattern), "")
        self.assertLess(
            urlpatterns.index(mounts["api-v2"]), urlpatterns.index(mounts["api"])
        )
