# 006 — Tasks

References: [specification](spec.md), [plan](plan.md).

- [x] Check the existing cluster, capacity, storage, remote Docker and registry.
- [x] Define isolation, resources and tunnel access.
- [x] Implement images, Nginx, manifests and isolated Django settings.
- [x] Validate unit tests and >=95% coverage.
- [x] Build/publish images on Jatobá.
- [x] Copy SQLite/media to a dedicated PVC and check the contents.
- [x] Deploy, test login/reads and verify persistence after restart.
- [x] Document operating commands and results.

## Evidence

Deployment completed; no changes to the production VM.

## Result on 29/11/2026

- Deployment available, 1 replica and 2/2 containers, namespace `babybuddy-test`.
- PVC `babybuddy-data`, 1Gi, Bound; Recreate strategy.
- Build and execution on Jatobá, without local Node/Django.
- Images pinned by digest in `deploy/k3s/kustomization.yaml`.
- Online SQLite backup and media transferred separately from the images.
- Contents of all `core_*` tables and media hashes identical before/after
  deployment and after replacing the pod. Original local data preserved.
- HTTP login with CSRF, authenticated reading of 1 profile and 74 activities,
  photo with equivalent SHA-256 and classic static files returning HTTP 200.
- User tunnel active and automatically reconnected after the pod restart.
- Point-in-time measurement: backend 88Mi/1m CPU, frontend 12Mi/1m CPU; local tunnel ~16 MB.
- Temporary registry credential removed from the PC after push; dedicated Django key.

## Tests and coverage

23 unit tests passed. New code measured: `babybuddy.settings.k3s_test`,
100% (10/10 statements). Expanded `.coveragerc.unit` scope: 249/249, 100%,
including unexecuted code. Only unit tests count toward this measurement.
Evidence file: `data/k3s-test/unit-coverage.json` (ignored by Git).

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage report --rcfile=.coveragerc.unit
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage json --rcfile=.coveragerc.unit -o data/k3s-test/unit-coverage.json
uv run --no-project --with black black --check babybuddy/settings/k3s_test.py babybuddy/tests/test_k3s_settings_unit.py
```

Dockerfiles, Nginx, YAML and the systemd unit are declarative configuration:
validated through real builds and execution, server dry-run, nginx -t and
systemd-analyze. These integrations do not count toward Python coverage.

```bash
docker --context jatoba-docker build --target backend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/backend:20261129-2 .
docker --context jatoba-docker build --target frontend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/frontend:20261129-1 .
docker --context jatoba-docker run --rm --user 1000:1000 192.168.10.1:5000/babybuddy-test/frontend:20261129-1 nginx -t
kubectl --context default apply --dry-run=server -k deploy/k3s
kubectl --context default apply -k deploy/k3s
kubectl --context default -n babybuddy-test rollout status deployment/babybuddy --timeout=60s
kubectl --context default -n babybuddy-test rollout restart deployment/babybuddy
kubectl --context default -n babybuddy-test rollout status deployment/babybuddy --timeout=60s
systemd-analyze --user verify ~/.config/systemd/user/babybuddy-test-tunnel.service
kubectl --context default -n babybuddy-test top pods --containers
git diff --check
```

The backend-image smoke test as UID 1000 ran `uv run --no-project python
manage.py check`, with a temporary key injected without printing its value. It
passed after enabling `UV_NO_CACHE=1`, fixing access to the build cache created as root.
Nginx -t, both builds, dry-run, rollout, HTTP and restart passed.
Documentation validation: 29 documents and 165 local references checked;
`git diff --check` found no errors.

## Limitations

The production VM was not changed. The copy does not synchronize new VM records.
The local-path volume depends on the single node; it does not provide high availability.
The preexisting warning about `babybuddy`/`core` model differences remains: applied
migrations had no pending changes, and no migration was generated automatically.
Tunnel installed/started, without automatic enable on login; it can be started
with the documented command. Guide: [operations](../../../deploy/k3s/README.md).
