# Baby Buddy Specifications

This folder brings together the project context and improvement specifications.
Its purpose is to keep requirements, decisions and acceptance criteria alongside
the code, guiding development and making it easier to resume work.

## Initial baseline

- Survey conducted on **2026-11-29**, on the `master` branch.
- Reference commit: `1638cfb02e2681c5a0c2f24fdf8d20048fda995a`.
- The baseline describes the local code and documentation inspected. The
  application, tests and deployment environment were not run during this survey.
- Subsequent developments are recorded in the [feature index](features/README.md).
  Proposals must be identified as proposals, not presented as existing features.

## Index

| Document                                       | Contents                                     |
| ---------------------------------------------- | -------------------------------------------- |
| [Project](projeto.md)                          | Purpose, features and current limitations    |
| [Architecture](arquitetura.md)                 | Technologies, modules, data and integrations |
| [Existing rules](regras.md)                    | Behavior relevant to future changes          |
| [Development](desenvolvimento.md)              | Execution and validation references          |
| [Features](features/README.md)                 | Planned features, organized into subfolders  |
| [Feature template](features/_template/spec.md) | Requirements and acceptance criteria         |

## How to use

1. Consult this baseline and inspect the related code before specifying a change.
2. Copy `features/_template/` to `features/NNN-english-feature-name/`, starting at `001`.
3. Record the problem, expected outcome, scope and verifiable acceptance criteria.
   Mark open questions as pending rather than inventing decisions.
4. Add the feature to `features/README.md` and update its status in `spec.md` as
   work progresses. Use `plan.md` for the technical solution and `tasks.md` to
   track execution.
5. During implementation, record relevant decisions and verification results.
6. On completion, update the affected baseline and user documentation in `docs/`,
   where applicable.

Suggested statuses: `draft`, `specified`, `in progress`, `completed` and
`cancelled`. Completed specifications retain their history; subsequent changes
may refer to them from another improvement.

Specifications may be written in Brazilian Portuguese, but feature names
(titles and folders) and source code must be in English. Follow Django conventions
and clean architecture principles as described in [AGENTS.md](../AGENTS.md).
`docs/` remains the user and configuration documentation. If information conflicts,
record observed and desired behavior separately, with their sources.
