# Container Release — Tasks

- [x] Single image and initialization with migrations, cache and static files.
- [x] Configuration for persistent volume and PostgreSQL through DATABASE_URL.
- [x] Documentation for execution, proxy, first account and backup.
- [x] Workflow triggered by v*._._ tags for GHCR.
- [x] Unit tests: four tests, 24/24 lines (100%) in babybuddy.container and
      babybuddy.settings.container, without excluding settings.
- [x] Image smoke test and restart with persistent volume.
- [x] Commit/push branch and tag v1.0.0.
- [x] GHCR publication verified.

```sh
uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.release -m unittest babybuddy.tests.test_container_unit
uv run --no-project --with coverage coverage report --rcfile=.coveragerc.release
```

Integration does not count toward unit coverage. Build executed in remote Docker on
Jatobá using the release target; Python/npm commands in the image go through uv run.

Linux amd64 smoke test in remote Docker: empty SQLite database received
careplans/countdowns/notifications migrations; Nuxt root, service worker and API returned
HTTP 200. After restart, HTTP 200, a single countdowns migration and media file
preserved. Supervised Nginx, Gunicorn and worker active. Synthetic data
in dedicated volume `babybuddy-release-smoke`; existing production/test environments intact.

## Publication confirmed

Release commit `7c50ce7d`; branch `feature/nuxt-workspace-migration` and tag
`v1.0.0` verified on origin. Workflow [46315253880](https://github.com/jairomr/babybuddy/actions/runs/46315253880) completed successfully.
Image `ghcr.io/jairomr/babybuddy:1.0.0`, Linux amd64; manifest accessible without
authentication, checked through `docker --context jatoba-docker buildx imagetools inspect`.
OCI digest: `sha256:6cff2b7ea759c77d975082a790ded3ec1d604301822812a7ad9fa8f6c53a4267`.
Disposable smoke container and volume removed. No production deployment.

## Release runtime correction — 1.0.1

User clarified that development use of uv does not require uv in the release
Dockerfile. Dedicated `deploy/release/Dockerfile` builds dependencies in a Python
venv and Nuxt in a Node stage; final image contains no uv binary. Startup uses
sys.executable, supervisor invokes installed Python/Gunicorn directly. Existing
k3s test image targets are retained. Release workflow now uses the dedicated file.

Unit tests: four passed; 25/25 lines (100%) in both measured modules, command
scope unchanged above. Tests assert the current Python executable is used.
The supplied incident log separately reports an empty SECRET_KEY; this change
does not replace the requirement to configure a stable key on the deployment.

1.0.1 smoke: built on Jatobá; `shutil.which('uv') is None` inside the image.
Empty SQLite database migrated successfully; Nuxt root and session API returned
HTTP 200. Explicit environment key supplied only to disposable test container.

1.0.1 published from commit `25298bad`, tag `v1.0.1`; branch and tag pushed.
GHCR manifest verified with imagetools inspect, digest
`sha256:f0369d34479b0084b18826e4477c3364ef7878c70ea18703969a8e6a18a5fa30`.
[Publication workflow](https://github.com/jairomr/babybuddy/actions/runs/46316916065).
Disposable smoke container/volume removed. No production deployment performed.

## Production PostgreSQL correction — 1.0.2

- Production settings now reject a non-PostgreSQL engine instead of using SQLite.
- Replaced psycopg2-binary with psycopg2 compiled using gcc, libc6-dev and libpq-dev
  in the dependency builder; final image installs system libpq5 only.
- Nginx retained with explicit user confirmation; no uv or Node in release runtime.
- Five unit tests passed, 27/27 lines (100%) in release startup/settings; includes
  missing secret and SQLite rejection, PostgreSQL acceptance and migration failure.
- Existing k3s backend build adapted to the source driver without changing its
  deployed configuration or data.

1.0.2 integration passed against isolated PostgreSQL 17.12: fresh migrations,
ORM write, Nuxt/API HTTP 200; restart retained the row with no duplicate migration.
Driver extension linked to `/lib/x86_64-linux-gnu/libpq.so.5` (verified using ldd).
Metadata confirms psycopg2-binary absent; uv, node, gcc and pg_config absent from
runtime PATH. Both release and k3s backend image builds passed. These integration
checks do not contribute to the 100% unit coverage reported above.

1.0.2 published from `423763f7`; branch/tag pushed. GHCR manifest verified:
`sha256:a9ed0896656e08b6d46d8f4bf581b1be3cdd487d76892e5c35fe503b2d2671df`.
[Publication workflow](https://github.com/jairomr/babybuddy/actions/runs/46317648118).
Temporary PostgreSQL/app containers, network, volume and test credentials removed.
No production database or deployment was changed.

## Distroless and uv correction — 1.0.3

- [x] Final image uses pinned distroless Python 3/Debian 13; LinuxServer is reference only.
- [x] Replace root requirements.txt/Pipfile with pyproject.toml and uv.lock.
- [x] Build uses uv sync --frozen --no-dev; uv, Node and compilers remain in build stages.
- [x] Resolve native libpq runtime dependencies with Debian packages, without ldd scraping.
- [x] Preserve /config and /app/www/public, persistent key, PUID/PGID and configured database.
- [x] Python initialization and process lifecycle, without shell/runuser/Supervisor/Nginx.
- [x] Update Gulp, CI setup and k3s dependency build to use uv lock.
- [x] Update devcontainer configuration to uv; full devcontainer build not executed.

Unit verification: `uv run coverage run --rcfile=.coveragerc.release -m unittest
babybuddy.tests.test_container_unit babybuddy.tests.test_container_runtime_unit`,
then `uv run coverage report --rcfile=.coveragerc.release`.
17 tests passed; 132/132 lines, 100% independently in container.py,
container_processes.py, container_media.py, container_wsgi.py and settings/container.py.
No integration checks counted toward this coverage. Black and git diff --check passed.
`uv sync --frozen`, `uv lock --check` and `uv run node --check gulpfile.js` passed.
Gulp task execution was not validated locally because root Node dependencies are absent.
CI matrix now starts at Python 3.11, the minimum supported by the existing pinned
multidict 7.2.1 dependency; production uses Python 3.13.

Real image checks on Jatobá: frontend, session API, service worker, dynamically
created media and traversal rejection; psycopg2 import and DB SELECT on PostgreSQL
and SQLite. uv, Node, npm, pip, shell, apt/dpkg, gcc, Nginx, runuser and Supervisor
absent from runtime PATH; no pip or uv Python module. Services run with non-root IDs.
Both containers stopped with exit 0 before restart.

Original stopped Swarm service/volume were not changed. Full volume backup stored
with mode0600 under ignored data/k3s-test/jatoba-before-1.0.3/config.tar.gz.
Migration tested on a separate cloned volume: all 7,828 original rows in 33 tables
preserved, plus identical secret key and all 3 media files. Volatile cache excluded
from row comparison because the running application updates it.
PostgreSQL compatibility fixture retained the original secret, media, Nginx config
bytes and user password hash. HTTP checks passed again on both engines after restart.

The k3s backend build using uv.lock also passed. Disposable PostgreSQL and cloned
SQLite containers/volumes/network and temporary test credentials were removed.
Original service remains linuxserver/babybuddy:2.8.0 with zero replicas.
Commit 980f2d40 and tag v1.0.3 pushed; publication workflow 46319887342 started.

GHCR 1.0.3 manifest verified with docker buildx imagetools inspect:
`sha256:c3bd2c8341489f7cac120e9d8a84dab8250e52acae418dfda9cce60a9d9b9efd`.
[Publication workflow](https://github.com/jairomr/babybuddy/actions/runs/46319887342).
Final workflow API polling hit the unauthenticated rate limit; publication is
confirmed by the actual registry manifest, not by a claimed final job status.

Pulled the published image by digest and executed its Python: psycopg2 imported
successfully, and the banned runtime tools/pip module were absent.
