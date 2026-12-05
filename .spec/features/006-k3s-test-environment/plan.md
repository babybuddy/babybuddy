# 006 — Technical Plan

References: [specification](spec.md), [tasks](tasks.md).

## Solution

Two containers in the same pod: static Nginx frontend (3000 and 8001) and Gunicorn
(8000), with one worker and two threads. Nginx forwards the API and classic interface
to Django; media is read from the PVC. Nuxt generate runs only during the remote build.
The port-forward exposes loopback only on the PC; CPU, database and services remain on Jatobá.

The k3s_test configuration inherits sandbox isolation, disables DEBUG, requires a
dedicated key through a Secret and serves versioned static files through WhiteNoise.
No model, business rule, endpoint or frontend contract changes. Infrastructure
responsibility stays in deploy/k3s and settings, without new domain dependencies.

Dedicated 1Gi local-path PVC for SQLite and media, one replica, Recreate.
Initialize the PVC with an online SQLite backup before applying the Deployment.
The temporary transfer pod does not run the application and is removed after use.
An init container runs migrations; subsequent updates preserve the PVC.
The registry Secret is reused in the new namespace; a Django key is generated for testing.

## Validation

Settings unit test with a mocked environment: missing/short secret, DEBUG disabled,
fixed SQLite/media despite DATABASE_URL, and loopback hosts. Coverage in
.coveragerc.unit includes the new module; other 005 unit tests serve as regressions.
Declarative Dockerfiles/Nginx/YAML validated by remote build, nginx -t, server-side
dry-run, probes, login, authenticated reads and restart with data comparison.

## Limits

Volume local to the single node: provides neither high availability nor external backup.
The local backup remains available; do not delete the PVC/namespace when updating.
The tunnel must be reopened if the served pod is replaced. Data is the 29/11/2026
copy, without automatic production synchronization.
