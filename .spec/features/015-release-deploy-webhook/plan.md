# Release Deploy Webhook — Plan

The existing workflow publishes both tags in the same build. Separate deploy job,
needs: image, environment: prod, contents: read access. Python stdlib helper
executed through uv run --no-project; validates HTTPS and host, blocks redirects,
uses a 30-second timeout, and fails on non-2xx responses. No automatic retry to
avoid duplicate deployments. HTTP unit tests use mocks; secret only through an
environment variable. No Django/API/schema changes. Test the helper with at least
95% line coverage.
