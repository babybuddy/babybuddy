"""No real webhook requests are made by these tests."""

import os
from unittest import TestCase
from unittest.mock import patch
from urllib.error import URLError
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
