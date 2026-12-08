# Tasks

- [x] Inspect loading state and timer reference.
- [x] Opt-in content preservation and prevention of overlapping polls.
- [x] Regressions for slow response, failure and identity change.
- [x] Tests/coverage, typecheck and Nuxt build in Docker on Jatobá.
- [x] Distribution image and evidence.
- [ ] Check the public server after upgrading.

## Validation on 30/11/2026

82 tests passed; overall line coverage 99.28%. Nuxt build and typecheck
passed in the `frontend-check` target of `deploy/k3s/Dockerfile`, with uv 0.9.11,
Node 24 and builder `babybuddy-release-check` (4 CPUs/6 GiB) on Jatobá.
Sources isolated in `~/builds/babybuddy-countdown-refresh`. Local Android log:
`artifacts/countdown-web-check.log`. The test checks DOM element identity
before/during/after a slow response and the absence of overlapping queries.
Nginx/distroless runtime and API unchanged; distribution version 1.0.6.
No manual visual inspection or public server update was performed.

Final review: refresh failure alert stays inside care-content,
without taking an additional grid column. Failure/retry regression passed;
1.0.6 is the recommended version, following the intermediate 1.0.5 publication.

## Publication

Source `50758427a5842ca1bcde36615a3453690449f2d2`, tag `v1.0.6`.
[Release](https://github.com/jairomr/babybuddy/actions/runs/46362780181) completed
successfully. `ghcr.io/jairomr/babybuddy:1.0.6` (Linux amd64), OCI digest
`sha256:f210b08dff1fd6f9ecf279c666d080c4f3b7d96534c61f5ba0d2913f29ee60c3`.
Manifest queried directly from GHCR. Line coverage of changed files:
CountdownWorkspace 96.9%, WorkspaceShell 96.66%, useResource 100%.
The public installation was not updated in this delivery.
