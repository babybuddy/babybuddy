# 013 — Tag Categories

Status: implemented and validated locally; deployment pending. Created on 2026-11-30.

User-defined categories organize tags and define the forms where they appear.
A category can enable multiple forms or all forms. Uncategorized tags
remain general. Changing category/scope never removes existing associations;
deleting a category keeps its tags uncategorized. Categories and tags use
their own Django permissions and the existing Ninja resource endpoints.

Category form: name and Use in forms, with visible options. Tag form:
optional category. Selection buttons grouped by category,
limited to enabled forms; already selected tags always remain visible.
Classification organizes suggestions; it is not an access restriction or a change
to legacy APIs. No category is inferred from existing tag names.

Acceptance: CRUD/permissions, scope validation, preservation of associations and deletion,
i18n, unit tests >=95% of new code, separate integration tests.
