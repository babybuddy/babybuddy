# Tag Categories — Tasks

- [x] Specify user-defined categories, scope and record preservation.
- [x] Models, migration, validation and Ninja integration.
- [x] Components, translation and tests.
- [x] Coverage and regressions; record visual and deployment limitations.

## Validation — 2026-11-30

- Category creation/editing through existing Ninja CRUD; optional category on
  tags; migration 0041 only creates the category and adds an FK with SET_NULL.
- Reusable multiple selection, grouping and filtering by form;
  already associated tags are not removed by scope changes.
- pt_BR catalog updated and compiled. Categories are user-entered data.

Backend unit tests (31 tests):
`uv run coverage run --rcfile=.coveragerc.tag-categories -m django test api_v2.tests.test_tag_categories_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit --settings=babybuddy.settings.test --noinput`
followed by `uv run coverage report --rcfile=.coveragerc.tag-categories`:
core/tag_categories.py 20/20, core/tag_category_forms.py 14/14 and
form_projection.py 92/92: 100% in each module, total 126/126.

Separate integration: `uv run manage.py test api_v2.tests.test_tag_categories_integration api_v2.tests.test_workspace_integration --settings=babybuddy.settings.test --noinput`:
13 tests passed, including migration, scopes, duplicate name, permissions,
category deletion preserving tags/associations and existing selection outside the scope.

Frontend: `uv run npm --prefix frontend run test:coverage`: 86 tests/11 files
passed. Lines in changed components: TagPicker 100%, MultiChoice 100%,
FormField 100%, RecordList 100%, ActivityIcon 100%, WorkspaceSidebar 95.45%.
The focused suite also passed (21 tests), TagPicker/MultiChoice 40/40 lines (100%).
`uv run npm --prefix frontend run typecheck` passed; Nuxt warns that local Node 20
is outside the supported range. The build image uses Node 24.

Visual check in a local preview with actual components and fictional data:
desktop 1280px and mobile 390px, light theme; mobile 390px in dark theme.
Multiple form selection and adding a tag verified in the browser,
with no overflow observed. This is not equivalent to validating every authenticated
flow on the public installation. The classic screen required login in the previous comparison.

No migration or production deployment was performed. Updating requires a new image and
running migration 0041. Preexisting Meta changes suggested by makemigrations
for other models were not included.
