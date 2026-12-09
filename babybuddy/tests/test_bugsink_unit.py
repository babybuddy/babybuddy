from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from django.http import HttpResponse, JsonResponse
from django.test import RequestFactory
from babybuddy.bugsink import configure, safe_event, validation_reports


class BugsinkTests(TestCase):
    @patch("babybuddy.bugsink.sentry_sdk.init")
    def test_configured_only_with_dsn(self, init):
        configure(None)
        init.assert_not_called()
        configure("https://public@example.test/2")
        self.assertIs(init.call_args.kwargs["before_send"], safe_event)

    def test_exception_contains_only_code_coordinates(self):
        event = {
            "exception": {
                "values": [
                    {
                        "type": "ValueError",
                        "value": "private",
                        "stacktrace": {
                            "frames": [
                                {
                                    "module": "api",
                                    "lineno": 1,
                                    "vars": {"password": "private"},
                                }
                            ]
                        },
                    }
                ]
            },
            "user": {"id": "private"},
            "request": {"data": "private"},
        }
        self.assertNotIn("private", str(safe_event(event, {})))
        self.assertIn("ValueError", str(safe_event(event, {})))
        self.assertIsNone(safe_event({"message": "private"}, {}))

    @patch("babybuddy.bugsink.sentry_sdk.capture_message")
    def test_reports_validation_without_values(self, capture):
        request = RequestFactory().post("/api/v2/workspace/resources/medication/")
        request.resolver_match = SimpleNamespace(
            route="workspace/resources/<kind>/", kwargs={"kind": "medication"}
        )
        for response in [
            JsonResponse({"errors": {"time": ["private"]}}, status=422),
            HttpResponse(b"bad", status=422, content_type="application/json"),
            HttpResponse(status=200),
        ]:
            self.assertIs(validation_reports(lambda req: response)(request), response)
        self.assertEqual(capture.call_count, 2)
        tags = capture.call_args_list[0].kwargs["tags"]
        self.assertEqual(tags["fields"], "time")
        self.assertEqual(tags["resource"], "medication")
        self.assertNotIn(
            "private",
            str(safe_event({"message": capture.call_args.args[0], "tags": tags}, {})),
        )
