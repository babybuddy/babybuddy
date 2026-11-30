# Note Attachments — Tasks

- [x] Model/migration 0042 and private storage.
- [x] Validation/persistence service and authenticated Ninja endpoints.
- [x] Reusable component, translations and form integration.
- [x] Unit tests >=95%, integration and visual component verification.

## Evidence — 2026-11-30

Backend unit tests: `uv run coverage run --rcfile=.coveragerc.note-attachments -m django test api_v2.tests.test_note_attachments_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit --settings=babybuddy.settings.test --noinput`, followed by `uv run coverage report --rcfile=.coveragerc.note-attachments`.
36 tests passed. Scope: note_attachments (core and API), the attachments service,
resources and workspace API. 398/399 lines (99.75%); new modules 102/102 (100%).
ORM, storage and authorization isolated in unit tests.

Separate integration: `uv run manage.py test api_v2.tests.test_note_attachments_integration api_v2.tests.test_workspace_integration --settings=babybuddy.settings.test --noinput`.
14 tests passed. Functional coverage: multiple uploads, preview, download,
permissions, note association, preservation of the legacy image, disabled uploads,
validation failure without creating a note and cleanup after commit/deletion.

Frontend: `uv run npm --prefix frontend run test:coverage` — 88 tests in 12
files; overall line coverage 99.31%, NoteAttachments 100%, DataForm 100%,
RecordEditor 98.48%. Tests exercise selection, preview, removal, undo,
Object URL cleanup and multipart submission through the actual editor.
`uv run npm --prefix frontend run typecheck` passed; pre-existing warning that
local Node 20 is outside Nuxt's supported range. The published build uses Node 24.
The pt_BR catalog was compiled with `uv run manage.py compilemessages -l pt_BR --ignore=.venv --settings=babybuddy.settings.test`.

Visual: actual component in a local preview with fictional data, at 1280x720 and 390x844,
in light and dark themes. Checked photo/document, pending file, name wrapping,
pending removal and undo. No overflow observed. The classic comparison available
in the previous stage required login; Note.image field compatibility was verified
by integration. No end-to-end validation on the public site or changes to real data.

Deployment pending: no migration executed in production, no image published
in this task. Backup must include the database, legacy media and new private
directory. The migration only adds a table; it does not convert SQLite/PostgreSQL.

## Cloudflare follow-up — 2026-11-30

- [x] Aggregate budget of 90 decimal MB, with pre-submission validation in the editor.
- [x] Include the legacy image in the backend total; translated error preserves pending files.
- [x] Tests for the exact limit, excess, UTF-8 fields, legacy image and blocking network requests.

Same unit/integration commands above: 37 backend unit tests passed,
401/402 lines (99.75%); new attachment modules remain at 100%. Integration:
14 tests passed. `uv run npm --prefix frontend run test:coverage`: 90 tests
passed, overall line coverage 99.32%; noteUploads 100%, NoteAttachments 100%, editor
98.50%. Typecheck and pt_BR compilation passed (same local Node warning).
The visual change is limited to help text; it does not modify layout or tokens.
We did not inspect the plan/limit configured in the Cloudflare zone. No deployment
or image publication. Official source recorded in the spec.

## Individual file limit — 2026-11-30

Limit reduced to 10 decimal MB per file in the backend and editor, keeping
90 MB per submission. English/pt_BR help and errors updated. Regressions cover
exactly 10 MB, one byte above, empty files, the legacy image and the multipart total.
Validation with the same commands: 37 backend unit tests and 14 integration tests passed;
402/403 lines in the backend scope (99.75%), attachments service 100%.
Frontend: 90 tests passed, overall line coverage 99.32%, noteUploads 100% of lines
and branches. Typecheck and pt_BR compilation passed. No deployment performed.
