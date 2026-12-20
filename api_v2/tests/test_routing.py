from django.test import SimpleTestCase
from django.urls import resolve, reverse

from api.views import ChildViewSet


class APIRoutingTests(SimpleTestCase):
    def test_health_works_through_the_project_urlconf_and_middleware(self):
        self.assertEqual(reverse("api-v2:health"), "/api/v2/health/")
        response = self.client.get("/api/v2/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_legacy_children_route_is_unchanged(self):
        self.assertEqual(reverse("api:child-list"), "/api/children/")
        match = resolve("/api/children/")

        self.assertEqual(match.namespace, "api")
        self.assertIs(match.func.cls, ChildViewSet)

    def test_legacy_api_root_is_unchanged(self):
        self.assertEqual(reverse("api:api-root"), "/api/")
        self.assertEqual(resolve("/api/").namespace, "api")

    def test_openapi_is_separate_and_documents_the_health_contract(self):
        response = self.client.get("/api/v2/openapi.json")

        self.assertEqual(response.status_code, 200)
        schema = response.json()
        self.assertEqual(schema["info"]["version"], "2.0.0")
        self.assertEqual(
            set(schema["paths"]),
            {
                "/api/v2/app-updates/",
                "/api/v2/app-releases/",
                "/api/v2/app-releases/latest/download/",
                "/api/v2/app-releases/{release_id}/status/",
                "/api/v2/app-releases/{release_id}/download/",
                "/api/v2/health/",
                "/api/v2/mcp/",
                "/api/v2/offline/capabilities/",
                "/api/v2/offline/operations/{key}/",
                "/api/v2/children/{child_id}/diaper-inventory/",
                "/api/v2/children/{child_id}/diaper-inventory/profile/",
                "/api/v2/children/{child_id}/diaper-inventory/stock/",
                "/api/v2/diaper-inventory/alerts/",
                "/api/v2/treatments/",
                "/api/v2/treatments/{treatment_id}/record/",
                "/api/v2/treatments/{treatment_id}/activation/",
                "/api/v2/care-events/",
                "/api/v2/audit/",
                "/api/v2/connected-apps/",
                "/api/v2/connected-apps/{app_id}/rename/",
                "/api/v2/connected-apps/{app_id}/replace/",
                "/api/v2/connected-apps/{app_id}/revoke/",
                "/api/v2/overview/activity-summary/",
                "/api/v2/baths/summary/",
                "/api/v2/custom-activities/",
                "/api/v2/custom-activities/catalog/{kind}/",
                "/api/v2/custom-activities/catalog/{kind}/{pk}/",
                "/api/v2/custom-activities/definitions/",
                "/api/v2/custom-activities/definitions/{pk}/",
                "/api/v2/custom-activities/entries/",
                "/api/v2/custom-activities/start/",
                "/api/v2/custom-activities/schedules/",
                "/api/v2/custom-activities/schedules/decision/",
                "/api/v2/custom-activities/entries/{pk}/finish/",
                "/api/v2/reports/",
                "/api/v2/reports/{report_id}/",
                "/api/v2/notes/{note_id}/attachments/{attachment_id}/",
                "/api/v2/countdowns/",
                "/api/v2/countdown-presets/",
                "/api/v2/countdown-presets/{pk}/",
                "/api/v2/countdowns/start/",
                "/api/v2/countdowns/{pk}/",
                "/api/v2/countdowns/{pk}/cancel/",
                "/api/v2/countdowns/{pk}/notes/",
                "/api/v2/push/",
                "/api/v2/push/subscriptions/",
                "/api/v2/push/subscriptions/{pk}/disable/",
                "/api/v2/upcoming/",
                "/api/v2/calendar/",
                "/api/v2/treatments/{treatment_id}/confirm/",
                "/api/v2/treatments/{treatment_id}/skip/",
                "/api/v2/feeding-summary/",
                "/api/v2/care-insights/",
                "/api/v2/session/",
                "/api/v2/session/language/",
                "/api/v2/overview/latest-activities/",
                "/api/v2/measurements/growth/{kind}/",
                "/api/v2/measurements/bmi-estimates/",
                "/api/v2/pdf-reports/",
                "/api/v2/pdf-reports/{report_id}/download/",
                "/api/v2/milestones/",
                "/api/v2/milestones/observation/",
                "/api/v2/milestones/definitions/form/",
                "/api/v2/milestones/definitions/",
                "/api/v2/session/login/",
                "/api/v2/session/connect/",
                "/api/v2/session/logout/",
                "/api/v2/dashboard/",
                "/api/v2/activity-charts/",
                "/api/v2/workspace/",
                "/api/v2/workspace/history/",
                "/api/v2/workspace/resources/{kind}/",
                "/api/v2/workspace/resources/{kind}/{pk}/",
                "/api/v2/workspace/resources/{kind}/{pk}/delete/",
                "/api/v2/workspace/forms/{kind}/",
                "/api/v2/workspace/timers/{pk}/restart/",
                "/api/v2/workspace/timers/{pk}/status/",
                "/api/v2/workspace/timers/start/",
                "/api/v2/workspace/users/{pk}/unlock/",
                "/api/v2/workspace/account/{section}/",
                "/api/v2/workspace/credentials/",
                "/api/v2/workspace/password-reset/",
                "/api/v2/workspace/password-reset/{uid}/{token}/",
                "/api/v2/workspace/password-reset/confirm/",
            },
        )
        self.assertIn("200", schema["paths"]["/api/v2/health/"]["get"]["responses"])
        self.assertEqual(reverse("api:openapi-schema"), "/api/schema")

    def test_mcp_documents_one_bearer_authenticated_json_endpoint(self):
        schema = self.client.get("/api/v2/openapi.json").json()
        path = reverse("api-v2:mcp")
        alias = reverse("api-v2:mcp-no-slash")
        self.assertEqual(path, "/api/v2/mcp/")
        self.assertEqual(alias, path.rstrip("/"))
        self.assertNotIn(alias, schema["paths"])
        self.assertEqual(set(schema["paths"][path]), {"post"})
        operation = schema["paths"][path]["post"]
        self.assertEqual(operation["security"], [{"Token": []}])
        self.assertEqual(
            schema["components"]["securitySchemes"]["Token"],
            {"type": "http", "scheme": "bearer"},
        )
        body = operation["requestBody"]
        self.assertTrue(body["required"])
        self.assertIn("application/json", body["content"])

    def test_documentation_is_available_under_the_new_prefix(self):
        response = self.client.get("/api/v2/docs")

        self.assertEqual(response.status_code, 200)

    def test_unknown_new_endpoint_returns_not_found(self):
        response = self.client.get("/api/v2/children/")

        self.assertEqual(response.status_code, 404)
