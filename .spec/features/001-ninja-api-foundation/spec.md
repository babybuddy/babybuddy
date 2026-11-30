# 001 — Ninja API Foundation

- Status: complete
- Created: 2026-11-29
- Updated: 2026-11-29
- Priority: undefined
- Baseline: `master`, commit `1638cfb02e2681c5a0c2f24fdf8d20048fda995a`.

Documents: [plan](plan.md) and [tasks](tasks.md).

## Objective and scope

Adopt Django Ninja for every new endpoint and reserve a prefix independent of the
existing DRF API. Create the API foundation with its own liveness endpoint,
documentation and schema, preserving current clients' routes and contracts.

This delivery does not migrate existing business endpoints or implement new token
authentication. Full migration from Pipenv to a uv project also remains outside
this delivery; execution uses uv with the current dependencies.

## Requirements

- RF-01: new endpoints use Ninja under `/api/v2/`, namespace `api-v2`.
- RF-02: `/api/`, `/api/children/` and other DRF endpoints retain their contracts.
- RF-03: `GET /api/v2/health/` returns HTTP 200 and exactly `{"status": "ok"}`,
  without authentication, database access or external services. Writes return 405.
- RF-04: docs and OpenAPI live at `/api/v2/docs` and `/api/v2/openapi.json`.
- RF-05: future operations inherit session authentication; each feature defines
  permissions explicitly. The public health exception is explicit.
- RF-06: isolated unit tests achieve at least 95% coverage of new or changed
  production code. Routing checks are measured separately.

## Acceptance criteria

- [x] Health responds with the contract above and rejects write methods.
- [x] Namespace, prefix, docs and schema are independent of the legacy API.
- [x] Legacy route resolution and the applicable regression suite pass.
- [x] Unit tests pass and at least 95% coverage is demonstrated through uv.
- [x] The Ninja convention is recorded in `AGENTS.md` and the documentation.

## Decisions

- Use `/api/v2/` before including legacy routes in the shared URLconf.
- Health is liveness only, without database diagnostics or data exposure.
- Do not create an artificial domain layer for a static response. Future business
  rules belong outside HTTP handlers.
- Public docs and schema contain only this API's contract.

## Outcome

Ninja API implemented at `/api/v2/`, with independent liveness endpoint, docs and
schema. Validation: 585 tests passed, including 13 new tests, 571 regression tests
and 1 isolated legacy test. Unit-only coverage of this feature's scope reached
100%. Commands and limitations are in `tasks.md`; no deployment was performed.
