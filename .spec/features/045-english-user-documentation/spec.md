# 045 — English User Documentation

- Status: completed locally
- Created: 2026-12-01
- Code reference: web edcc091e plus existing working-tree changes; app 4d529f3

## Problem and objective

Create an independent English guide explaining current web/app menus, screenshots,
improvements and compatibility, with a changelog and GitHub Pages preparation.
The user explicitly warned that old screens have been removed; current source
and new captures take precedence over older documentation.

## Scope

- Dedicated `documentation/` tree with its own MkDocs config, Markdown and images.
- Every current top-level menu, app auxiliary controls, units and compatibility.
- New synthetic browser captures and Flutter previews; distinguish local development.
- Build/preview/deployment instructions. No push or Pages publication requested.

## Acceptance

- [x] Menu inventory matches current navigation; obsolete Journal tab is excluded.
- [x] Current screenshots have documented provenance and no private records.
- [x] English guide, changelog and independent Pages configuration are complete.
- [x] Strict build, local links and browser rendering are verified.

Documentation only: no business rules, runtime/API changes or artificial unit
coverage requirement. See [plan](plan.md) and [tasks](tasks.md).
