"""No real webhook requests are made by these tests."""

import os
import socket
import ssl
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from babybuddy import release_deploy


class ReleaseDeployTests(TestCase):
    def test_invalid_urls_never_send_requests(self):
        for url in (
            "",
            "http://example.test/token",
            "https:///token",
            "https://user@example.test/token",
            "https://[invalid",
        ):
            with (
                patch.dict(os.environ, {"EASYPANEL_DEPLOY_WEBHOOK": url}),
                patch.object(release_deploy, "build_opener") as opener,
            ):
                self.assertEqual(release_deploy.main(), 1)
                opener.assert_not_called()

    def test_success_failure_and_timeout_do_not_log_secret(self):
        url = "https://example.test/private-token"
        with (
            patch.dict(os.environ, {"EASYPANEL_DEPLOY_WEBHOOK": url}),
            patch.object(release_deploy, "build_opener") as opener,
        ):
            response = opener.return_value.open.return_value.__enter__.return_value
            for status, result in ((200, 0), (202, 0), (302, 1), (500, 1)):
                response.status = status
                with self.assertLogs(release_deploy.logger) as logs:
                    self.assertEqual(release_deploy.main(), result)
                self.assertNotIn("private-token", str(logs.output))
                if result:
                    self.assertIn(f"status={status}", logs.output[0])
            self.assertEqual(opener.return_value.open.call_args.kwargs, {"timeout": 30})
            self.assertEqual(opener.return_value.open.call_args.args[0].full_url, url)
            for error in (URLError(url), OSError(url)):
                opener.return_value.open.side_effect = error
                with self.assertLogs(release_deploy.logger) as logs:
                    self.assertEqual(release_deploy.main(), 1)
                self.assertNotIn("private-token", str(logs.output))

    def test_redirects_are_disabled(self):
        self.assertIsNone(
            release_deploy.NoRedirect().redirect_request(
                None, None, 302, "", {}, "http://example.test"
            )
        )

    def test_http_errors_report_status_without_secret_or_response_body(self):
        url = "https://example.test/private-token"
        for status in (301, 302, 307, 308, 401, 403, 404, 405, 429, 500, 503):
            with self.subTest(status=status):
                body = BytesIO(b"private-token")
                error = HTTPError(url, status, url, {"Location": url}, body)
                with (
                    patch.dict(os.environ, {"EASYPANEL_DEPLOY_WEBHOOK": url}),
                    patch.object(release_deploy, "build_opener") as opener,
                    self.assertLogs(release_deploy.logger) as logs,
                ):
                    opener.return_value.open.side_effect = error
                    self.assertEqual(release_deploy.main(), 1)
                self.assertIn(
                    f"deploy_webhook_rejected status={status}", logs.output[0]
                )
                self.assertNotIn("private-token", str(logs.output))
                self.assertTrue(body.closed)
                opener.return_value.open.assert_called_once()

    def test_transport_failures_report_safe_categories(self):
        url = "https://example.test/private-token"
        for error_type, category in (
            (ssl.SSLCertVerificationError, "tls_certificate"),
            (ssl.SSLError, "tls"),
            (socket.gaierror, "dns"),
            (TimeoutError, "timeout"),
            (ConnectionRefusedError, "connection_refused"),
            (ConnectionResetError, "connection_reset"),
            (OSError, "network"),
        ):
            for wrapped in (False, True):
                with self.subTest(category=category, wrapped=wrapped):
                    error = error_type(url)
                    if wrapped:
                        error = URLError(error)
                    with (
                        patch.dict(os.environ, {"EASYPANEL_DEPLOY_WEBHOOK": url}),
                        patch.object(release_deploy, "build_opener") as opener,
                        self.assertLogs(release_deploy.logger) as logs,
                    ):
                        opener.return_value.open.side_effect = error
                        self.assertEqual(release_deploy.main(), 1)
                    self.assertIn(f"category={category}", logs.output[0])
                    self.assertNotIn("private-token", str(logs.output))
                    opener.return_value.open.assert_called_once()
