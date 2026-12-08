# 006 — K3s Test Environment

- Status: completed.
- Created on: 2026-11-29.
- Priority: current delivery.

Documents: [plan](plan.md), [tasks](tasks.md).

## Problem and goal

Run the feature 005 test environment on Jatobá's k3s to reduce resource use on
the user's computer. Preserve the production VM, local SQLite copy and media.

## Scope and requirements

- RF-01: remote build on Jatobá's Docker; images without personal data or credentials.
- RF-02: babybuddy-test namespace, dedicated PVC, one replica and Recreate strategy.
- RF-03: copy SQLite consistently and check counts and media hashes.
- RF-04: serve precompiled Nuxt through Nginx and Django through Gunicorn; no dev servers.
- RF-05: access through a loopback port-forward, preserving local URLs 3000/8001.
- RF-06: isolated settings, a dedicated Django key and resource limits.
- RF-07: restart the pod without losing data; document updates and recovery.

## Acceptance criteria

- [x] Remote builds, rollout and HTTP access work.
- [x] Data and photo checked in the PVC and preserved after restart.
- [x] No changes to the production VM or original local data.
- [x] New Python configuration has unit tests and >=95% coverage.
- [x] Manifests validated on the server and commands/evidence documented.

## Decisions

Default cluster at k3s.jatoba.gcl.app.br, node jairo-jatoba, local-path storage.
Use the existing registry with the credential already used by the cluster. Do not
create an Ingress/NodePort: access remains limited to the authenticated kubectl tunnel.

## Outcome

Environment deployed on Jatobá, with data checked after restart and access through
a local tunnel with automatic reconnection. See [operations](../../../deploy/k3s/README.md)
and [evidence](tasks.md).
