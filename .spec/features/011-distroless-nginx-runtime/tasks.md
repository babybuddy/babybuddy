# Tasks and Acceptance

## Implementation and validation — 29/11/2026

- [x] Inspect LinuxServer 2.8.0 image and persisted configuration without changing the original volume.
- [x] Restore Nginx in distroless; Nginx serves Nuxt/static, Django on 127.0.0.1:3000.
- [x] Recognize HTTPS only from TCP peers in 10.0.0.0/8; preserve CSRF.
- [x] Migrate default configuration with backup; reject unknown customization without overwriting it.
- [x] 21 unit tests, 172/172 lines (100%) in runtime modules measured by `.coveragerc.release`.
- [x] Docker build on Jatobá with dedicated builder, 4 CPUs/6 GiB.
- [x] Real HTTP: HTTPS login without CSRF_TRUSTED_ORIGINS, rejection of external origin and invalid token.
- [x] Peer outside 10/8 rejected even when forging X-Forwarded-For=10.11.0.6.
- [x] Nuxt, static files, media, service worker and classic login; missing assets/API return 404.
- [x] Gunicorn inaccessible over the Docker network; processes run with UID 911.
- [x] Absence of shell, uv, pip, npm, Node, gcc, apt and dpkg; psycopg2/libpq import passed.
- [x] Upgrade of SQLite fixture from 1.0.3: user, child, key, media and Nginx backup preserved.
- [x] Isolated PostgreSQL 17: migrations and session through Nginx passed.
- [x] SIGTERM exits with code 0; restart preserves data and login; Nginx termination stops container with code 1.
- [x] GHCR 1.0.4 publication and HTTP test of image downloaded by digest.
- [ ] Deployment on the public server and login on actual Android/browser clients.

## Reproduction and evidence

Remote sources: `/home/jairomr/builds/babybuddy-proxy-fix` on Jatobá.
All tests in Docker, without writes to the family's backend. HTTP containers
with 2 CPUs/2 GiB and clients with 1 CPU/512 MiB. Isolated networks 10.254.84.0/24
(trusted) and 172.30.84.0/24 (untrusted); no published ports.

Unit tests in container `babybuddy-k3s-uv-check` (2 CPUs/3 GiB):
`uv sync --frozen`, `uv run coverage run --rcfile=.coveragerc.release -m unittest babybuddy.tests.test_container_unit babybuddy.tests.test_container_runtime_unit babybuddy.tests.test_container_nginx_unit`,
`uv run coverage report --rcfile=.coveragerc.release`.

Build: `docker buildx build --builder babybuddy-release-check --load --progress plain -f deploy/release/Dockerfile --target release --build-arg VERSION=1.0.4 -t ghcr.io/jairomr/babybuddy:1.0.4 .`.
Validated local image: `sha256:777fa2da19bd0a6e737c4e1c0549766dc4991cef9e3826aa8be28798657989a0`.
Nginx 1.26.3; distroless base pinned in the Dockerfile. This local ID is not a publication digest.

HTTP regression: `deploy/release/tests/nginx_http_check.py trusted|untrusted`,
run with `uv run --no-project python` in a Docker client on the respective network.
Logs in `/home/jairomr/projetos/babybuddy-for-android/artifacts/nginx-*.log`.

Limitations: synthetic fixture, not a copy of personal data; PostgreSQL validated
with a fresh database, not a production dump. Media reads validated; photo upload
from a device and IPv4-mapped IPv6 peer not exercised. Actual Nginx failure and
unit-level supervision verified; failures of every service were not induced in production.
The production target was not identified and was not changed.

## Publication

Source: commit `928108c59c6ae0255abcdd5718941f1fe8f9b721`, tag `v1.0.4`.
[Container Release](https://github.com/jairomr/babybuddy/actions/runs/46326202676)
completed successfully. Image `ghcr.io/jairomr/babybuddy:1.0.4`, OCI digest
`sha256:2a3615741a86a6ffd99315ccc26ed245913ae4cf3db9e3f31639b6eea4a952d8`.
Linux amd64 platform. Image downloaded on Jatobá, OCI revision/version checked,
container recreated by digest with the same synthetic volume. HTTP regression for
HTTPS login, CSRF, API v1/v2, Nuxt, static files and media passed again.
Evidence: `nginx-published-pull.log`, `nginx-published-http.log` in artifacts.
