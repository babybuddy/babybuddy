# Release Deploy Webhook — Tasks

- [x] Version/latest tags and dependent job using the prod environment.
- [x] Secret referenced, without persisting its value in code.
- [x] HTTPS helper with timeout, logs without URL and blocked redirects.
- [x] 3 unit tests passing; coverage 29/29 lines (100%).
- [x] YAML validated and needs/environment/tags contracts checked.
- [ ] Confirm build/push in GitHub Actions and webhook response.
- [ ] Confirm installation health after deployment.

Commands: uv run coverage run --rcfile=.coveragerc.deploy -m unittest babybuddy.tests.test_release_deploy_unit;
uv run coverage report --rcfile=.coveragerc.deploy. HTTP and environment mocked,
success, HTTP error, network error, timeout (OSError) and invalid URL exercised.
