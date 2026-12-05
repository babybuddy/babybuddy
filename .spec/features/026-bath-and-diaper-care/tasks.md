# 026 — Tasks

- [x] Definir banho com horário e somente observações opcionais.
- [x] Inspecionar formulário clássico de fralda em navegador (2026-11-30): criança,
      horário, escolhas Molhado/Sólido, cores diretas, quantidade, notas/tags avançadas.
      Inspeção visual em tema escuro; sem gravação. Banho não tem equivalente clássico.
- [x] Backend, migração e frontend web.
- [x] Android, rascunhos, compatibilidade e escolhas diretas de pomada.
- [x] Testes unitários >=95%, integração e regressões.
- [x] Inspeção visual, APK e publicação LAN preservando banco/assinatura.

Evidências registradas abaixo.

## Validation — 2026-11-30

- Backend: 6 unit tests, **83/83 lines, 100%**, branches 100%. Full new models,
  forms, migration, summary service and Ninja transport. ORM, clock and permissions
  mocked at boundaries; shared projection checks preserve Yes/No/unknown and default.
  `.coveragerc.unit` extended; no claim of repository-wide coverage.
  `uv run coverage run --rcfile=.coveragerc.bath-care -m django test api_v2.tests.test_bath_care_unit --settings=babybuddy.settings.test`
  and `uv run coverage report --rcfile=.coveragerc.bath-care`.
- Integration: 2 bath/cream tests pass on disposable SQLite, covering CRUD, future
  time, retroactive records, summary, anonymous/denied access and legacy edits.
  Regression command included overview/incident integration, routing and core forms:
  85 passed initially; only OpenAPI inventory needed the additive bath route.
  After updating inventory, all 6 routing tests passed. `makemigrations --check
--dry-run` reports no pending model changes.
- Web: **160 tests passed**, new BathSummary and changed CareOverview measured
  together: **47/47 lines (100%)**, branches 91.48%. Existing icons rendered through
  shared ActivityIcon; unrelated color tokens unchanged. `uv run npm --prefix
frontend run test:coverage -- --coverage.include='app/components/workspace/BathSummary.vue'
--coverage.include='app/components/workspace/CareOverview.vue' --coverage.reportsDirectory=coverage/baths`.
  Typecheck passed using Node 24 on PATH. Distroless frontend/backend image built.
- Browser synthetic data: classic diaper form inspected before editing; new bath
  saved without notes; diaper saved with cream Yes and read back; default No checked.
  Desktop dark details inspected; mobile 390×844 light bath form inspected with
  fixed Save/Cancel actions. Overview showed latest bath and history link. Screenshot:
  [mobile bath](evidence/bath-mobile-light.png). No family care records written.
- Android validation and APK are tracked in sibling repository feature 017;
  feature 016 remains in progress and is not declared complete by this delivery.

## Deployment

Published `babybuddy-custom-preview:20261130-bath-care` on existing LAN port 18767,
same `maria-config` volume and runtime configuration, internal Nginx preserved.
Online backup `/config/data/before-bath-care.sqlite3` integrity check passed.
Post-migration comparison verified all old columns of **35 tables**, excluding only
user last_login. Existing 17 diapers retained; rash_cream NULL for all old records;
new bath table initially empty. Health HTTP 200; read-only service check with an
existing active authorized user confirmed bath summary and cream form default.
Previous image/container retained as `babybuddy-custom-preview-before-bath`, stopped
and restart disabled. Build log: `~/builds/babybuddy-custom-preview-20261130/build-bath-care.log`.
No PostgreSQL instance was migrated in this delivery; migration uses portable Django
schema operations, and SQLite existing-volume preservation was verified directly.
