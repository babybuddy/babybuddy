# 001 — Technical Plan

## Composition and dependencies

`api_v2/api.py` composes `NinjaAPI` with its own namespace and Django session
authentication. `api_v2/health.py` contains the liveness router and typed schema.
The main URLconf mounts this composition at `/api/v2/` before the DRF API.

This delivery includes no model, persistence, migration or business rule. The HTTP
layer returns a static response. The organization allows future features to add
routers that call use cases independent of HTTP.

Add Django Ninja 1.8.0 to `Pipfile` and `requirements.txt` to retain compatibility
with the existing installation. Run commands with `uv run --with-requirements
requirements.txt`, without invoking Pipenv. Do not replace the legacy package
managers and CI in this feature.

## Validation

- Handler unit tests with a mocked request, response contract, rejected writes,
  authentication configuration and independent API mounting.
- Routing integration tests with the Django client: real URLconf and middleware,
  docs, schema, health, 404 for a nonexistent v2 route and DRF route resolution.
- Existing suite to detect regressions in the shared URLconf mounting.
- `.coveragerc.unit` measures only the unit suite, covering `api_v2` and the changed
  URLconf, with a minimum threshold of 95%. Tests are excluded from the denominator;
  unexecuted production code remains included. Extend the configuration as future
  features add modules.
- Include `api_v2` in the existing overall coverage configuration.

## References

- [Django Ninja versioning](https://django-ninja.dev/guide/versioning/).
- [Django Ninja testing](https://django-ninja.dev/guide/testing/).
- [Django Ninja authentication](https://django-ninja.dev/guide/authentication/).

## Limitations

DRF remains responsible for the current API. Session authentication in Ninja does
not replace DRF's model permission rules. Health does not check dependency
availability. The unit-test gate runs locally; integrating the new measurement
into CI remains pending.
