# 005 — Nuxt Dashboard and Local Sandbox

- Status: completed.
- Created on: 2026-11-29.
- Authorized scope: implement the Nuxt Shadcn Dashboard frontend and copy the VM
  data for local SQLite testing, preserving production.

Documents: [plan](plan.md) and [tasks](tasks.md).

## Expected outcome

A Nuxt dashboard with shadcn-vue components, Django sessions, pt-BR translation,
child selection, summaries, searchable history and medication viewing.
Data comes exclusively from the local SQLite backend. The classic interface
remains available for creating/editing existing types during the migration.
Treatments, the dose calendar and countdowns remain specified in features
002/003/004; this delivery does not present them as implemented.

## Requirements

- RF-01: copy all collections available through the VM API and their media using
  GET only, without transferring users, passwords, tokens, webhooks or settings.
- RF-02: store the raw snapshot, media and validation evidence in a local directory
  ignored by Git; do not overwrite existing data during import.
- RF-03: use explicit local settings for SQLite, cache, media and notifications;
  production variables must not redirect writes to another database or storage.
- RF-04: frontend based on Nuxt Shadcn Dashboard, responsive and using real data;
  login, loading, error and empty states must work.
- RF-05: new Ninja API with Django sessions, CSRF, authorization and expired access handling.
- RF-06: preserve DRF contracts and all preexisting checkout changes.
- RF-07: deliver unit tests with at least 95% Python/JS coverage measured separately,
  relevant integrations, a build and local visual inspection.

## Acceptance criteria

- [x] Current VM snapshot and photo preserved, with counts/content checked.
- [x] Local import protected against non-SQLite destinations and populated databases.
- [x] Local login, child filter, summary and history work in Nuxt.
- [x] No frontend code knows the production token or address.
- [x] Tests, coverage, build, evidence and commands recorded in tasks.md.

## Visual reference

[Nuxt Shadcn Dashboard](https://nuxt.com/templates/nuxt-shadcn-dashboard),
[MIT source](https://github.com/dianprata/nuxt-shadcn-dashboard). Reuse the required
configuration and components, removing demos and hosting services unrelated to the project.
