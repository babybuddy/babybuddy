# Release Deploy Webhook — Tasks

- [x] Version/latest tags and dependent job using the prod environment.
- [x] Secret referenced, without persisting its value in code.
- [x] HTTPS helper with timeout, logs without URL and blocked redirects.
- [x] 5 unit tests passing; coverage 41/41 lines (100%).
- [x] YAML validated and needs/environment/tags contracts checked.
- [ ] Confirm build/push in GitHub Actions and webhook response.
- [ ] Confirm installation health after deployment.

Commands: uv run coverage run --rcfile=.coveragerc.deploy -m unittest babybuddy.tests.test_release_deploy_unit;
uv run coverage report --rcfile=.coveragerc.deploy. HTTP and environment mocked,
success, HTTP error, network error, timeout (OSError) and invalid URL exercised.

Diagnostic correction on 30/11/2026:

- [x] Visible status for non-2xx responses and HTTPError, including redirects.
- [x] Safe categories for DNS, timeout, TLS/certificate and connection.
- [x] Regressions verify absence of the token in logs, closing the error response
      and a single HTTP call, with mocked dependencies.
- [x] Coverage commands above repeated: 100% of the helper, without exclusions.
- [x] `uv run black --check babybuddy/release_deploy.py babybuddy/tests/test_release_deploy_unit.py`.

The provided CI log contains only `deploy_webhook_request_failed`; it does not
allow the original cause to be determined. No real webhook was called in this correction.
After publishing the updated helper, the next run will be able to distinguish
HTTP status from transport problems. Deployment and health checks remain pending.
