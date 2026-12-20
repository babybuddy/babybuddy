# Project instructions

These instructions apply to the entire Baby Buddy repository.

## Android release delivery

- Always publish every delivery APK to the production Baby Buddy API after
  building, signing and validating it on Jatobá, unless the user explicitly
  requests a test-only or unpublished build. A preview link alone is incomplete.
- Verify the published status, the update offered to the previous build and
  the SHA-256 of the authenticated download against the signed artifact.
  Report any failure and distinguish APK publication from web deployment.

## Visual quality is required for every interface change

- Design for clarity and visual polish from the start. Use the established
  design system, deliberate spacing, typography, aligned controls and a
  clear hierarchy. Give interactive choices distinct selected and focus
  states. Preserve keyboard access, accessibility and comfortable tap targets.
- Inspect the actual rendered flow before presenting it as ready. Check
  narrow and wide layouts, supported light and dark themes, empty and filled
  states, scrolling and the primary action. Fix visual issues and inspect
  again. Record evidence and explicitly identify any unverified states.

## Web interface changes

- Make all Baby Buddy web interface changes exclusively in the new Nuxt
  frontend. Treat the classic Django interface as read-only. Inspect it for
  workflow comparisons, but do not modify its templates, styles or scripts.

## Mandatory system review before changes

- Before editing, read the system overview, project instructions and relevant
  specifications. Trace the complete workflow across the Android app, web UI,
  API, business rules, storage and tests. Check all entry points, including
  shared navigation and parent screens, even when changing a single screen.
- Search both repositories for existing controls, components, state, services
  and validations. Identify where each choice is made and which source owns it.
  For example, use the child selected in the main selector for scheduling.
  Do not repeat that selection or label in the weekly schedule.
- Before implementing, briefly state what already exists, what will be reused
  and what is missing. Extend the existing implementation whenever possible.
  Explain any necessary duplication and verify the affected flows together.

## Language and naming

- Communicate with the user in Brazilian Portuguese. Planning and specification
  prose may also be written in Brazilian Portuguese.
- The project uses English. Always name features in English, including their
  titles and directory slugs, even when the request is written in Portuguese.
- Write all new or modified source code in English: module and file names,
  classes, functions, variables, model fields, API identifiers, test names,
  comments, and docstrings.
- Write source strings for user-facing messages in English and use Django's
  translation mechanisms for localized text. Brazilian Portuguese belongs in
  translation catalogs, not hard-coded source messages.
- Apply localization to the entire frontend, including navigation, chart labels,
  legends, tooltips, accessibility labels, placeholders, errors, and empty states.
  Use the active language and time zone for dates, weekday names, times, durations,
  numbers, and percentages. Do not hard-code a locale in requests or components;
  use translated plural forms and interpolation rather than concatenated phrases.
- Preserve existing public contracts unless changing them is part of the task.
  Apply these conventions to new work and intentional edits; avoid unrelated renames.

## Environment and commands

- Use `uv` as the required tool for Python versions, virtual environments,
  dependencies, and project execution. Run project commands through `uv run`,
  including Django management commands, tests, linters, and scripts.
- Do not use standalone `pip`, `pipenv`, `poetry`, or direct Python execution
  for project work. Do not install project dependencies into the system Python.
- Use `pyproject.toml` and `uv.lock` as the dependency source of truth, with
  `uv add`, `uv remove`, `uv lock`, and `uv sync` as appropriate. Builds and CI
  must use `uv sync --frozen`; do not restore Pipenv or requirements.txt as a
  parallel dependency source. Gulp tasks invoke `uv run` internally.
- Node/npm remain responsible for JavaScript dependencies and assets. Invoke
  their project commands through `uv run` as well; uv does not replace the
  JavaScript package manager.
- Keep documentation, scripts, and CI commands aligned with this convention
  when creating or modifying the relevant workflows.

- The published runtime must be distroless: no shell, package manager, `uv`, Node,
  or build tools. Build stages may use `uv` and Node; never copy those tools into
  the final image. Run the installed Python/Gunicorn directly at runtime.
  Repository development and validation commands continue to use `uv run`.
- Distroless must retain the internal Nginx. The user explicitly rejected its
  removal. Nginx serves the compiled frontend/static files and proxies Django
  to loopback Gunicorn. Trust forwarded HTTPS from direct peers in 10.0.0.0/8;
  preserve CSRF and authentication. The user authorized restoring this runtime; see feature 011. Do not replace Nginx with a WSGI workaround.
- Preserve the configured database: existing SQLite and PostgreSQL deployments
  must both remain supported without automatic conversion or an empty replacement.
  Compile `psycopg2` against the system
  libpq in a build stage; do not ship `psycopg2-binary` or compiler tools in the
  final release image. Keep Node confined to frontend build stages.

- Before changing container deployment contracts, inspect upstream Dockerfile and
  initialization scripts and record the source revision. Use them as a reference,
  not as a requirement to inherit their ready-made image. Preserve `/config`,
  `/app/www/public`, persistent secret keys and documented ports unless the user
  explicitly authorizes changing them. Test upgrades with an existing volume.

## Django and clean architecture

- Apply clean architecture principles to every new feature and improvement,
  while following Django conventions and the project's existing patterns.
- Separate business rules, application use cases, presentation, and infrastructure
  responsibilities. Keep dependencies directed toward business rules and use cases.
- Keep reusable business logic independent of HTTP requests, templates, and API
  serializers. Where domain rules can be expressed without Django, keep them free
  of framework and infrastructure imports.
- Keep views and API endpoints focused on authentication, authorization, input
  handling, use-case invocation, and response construction. Share business behavior
  between web and API entry points rather than duplicating it.
- Use Django models, QuerySets/managers, forms, migrations, authentication,
  permissions, transactions, and internationalization for their intended purposes.
  Use Django Ninja for all new API work; Django REST Framework remains only for
  maintenance of existing endpoints and compatibility with current consumers.
- Keep persistence and external integrations at explicit boundaries. Introduce
  application services or interfaces where they clarify use cases and isolate
  dependencies; do not add empty layers or generic wrappers around the ORM.
- Keep model invariants and database constraints coherent with application
  validation. Make transaction boundaries explicit when a use case coordinates
  multiple writes.
- Evolve the existing Django apps incrementally. Clean architecture does not
  require a repository-wide rewrite or replacing Django's standard facilities.
- Validate changed business rules and relevant Django integration paths with
  tests appropriate to the behavior being changed.

## Frontend reuse and theme consistency

- Build reusable components and shared styles for the new Nuxt frontend. Reuse
  existing components before duplicating presentation or interaction behavior.
- Preserve the approved visual design. Do not introduce a theme or expand a
  visual change to the entire application unless it is within the requested scope.
- Theme support must be complete across the frontend where the theme is exposed,
  not limited to a chart, component, or selected screen. Do not expose an incomplete
  theme as a finished feature.
- Use shared semantic color tokens for text, backgrounds, borders, icons, links,
  form controls, buttons, menus, tables, badges, charts, and tooltips. Avoid fixed
  light-theme colors and local overrides that leave other components inconsistent.
- Cover normal, hover, focus, selected, disabled, loading, empty, validation, and
  error states in every supported theme, including login and navigation screens.
  Check text and icon contrast against their actual backgrounds.
- Verify all screens of the new frontend in the browser in light and dark modes,
  on desktop and mobile, when introducing or changing shared theme tokens. Verify
  system preference and saved preference behavior when those options are exposed.
- Passing unit tests, coverage, or a build does not establish visual correctness.
  Record the screens and states actually inspected in the feature's `tasks.md`;
  do not claim complete theme support based on a single screenshot or screen.

## Icons and interaction parity

- Compare the corresponding classic screen before migrating a workflow. Preserve
  its direct actions, visible choices, quick-add shortcuts and confirmation rules.
  Do not replace one-tap choices with selects, remove shortcuts, or add typed
  confirmations unless the user explicitly requests that behavior change.
- Open and inspect the classic screen in the browser before changing its Nuxt
  counterpart; reading models or form fields alone is not a visual comparison.
  Check field order, grouping, selected defaults, toggle/radio controls, recent
  tags, advanced fields, mobile save actions and activity icons. Record the
  comparison and the new screen's verification in the feature's tasks.md.
- Give every known activity and resource an explicit, meaningful icon in the
  shared icon component. Do not reuse an unrelated generic activity/heartbeat
  icon for pumping, tummy time, measurements or other distinct concepts.
- Preserve established icon meanings when moving a classic workflow. Use the
  same icon for a concept across overview shortcuts, menus, lists, charts and
  timer conversion actions. Diaper changes must use the diaper icon.
- Reuse the project's icon library and shared SVG components. Do not scatter
  independent icon mappings or duplicate SVG markup across screens.
- Check rendered icon size, stroke, alignment and contrast in context. Button
  styles must not silently shrink activity icons or make them hard to recognize.
  Verify selected, disabled, light/dark and narrow-screen states.
- Hide decorative icons from assistive technology when adjacent text supplies
  the label. Give icon-only controls translated accessible names and visible
  focus states. Do not make meaning depend only on color or an icon.

## API framework and routing

- Implement every new API endpoint with Django Ninja, using typed schemas and
  routers. Keep business logic outside HTTP handlers as described above.
- Mount new endpoints under `/api/v2/`, with the `api-v2` URL namespace and
  composition in `api_v2/api.py`. Preserve existing DRF endpoints under `/api/`.
- Do not replace or rename legacy routes as a side effect of adding features.
  Verify routing and contract compatibility when changing the shared URLconf.
- Explicitly specify authentication and authorization for each feature. The
  Ninja API defaults to Django session authentication; public endpoints must
  deliberately opt out. Legacy DRF permissions and token authentication are not
  automatically inherited by Ninja.

## Unit tests and coverage

- Every new or changed executable behavior must have corresponding unit tests,
  delivered with the implementation. This includes fixes, scripts, and frontend
  behavior, not only business services. Add regression tests for bug fixes.
- Isolate units with mocks or fakes at dependency boundaries: persistence,
  network clients, external services, filesystem access, clocks, and randomness
  as relevant. Unit tests must be deterministic and independent of real services.
- Test the actual implementation and observable outcomes. Do not mock the unit
  under test or replace its business rules with mocks just to obtain coverage.
- Require at least 95% unit-test line coverage of new or changed production code
  in each feature. Include unexecuted code in the measurement; a repository-wide
  average must not conceal insufficient coverage of the delivered feature.
- Measure unit-test coverage separately from integration and end-to-end coverage.
  Do not use other test types to meet the 95% unit-test threshold, or omit new
  executable code merely to pass it. Inspect existing coverage exclusions.
- Cover successful behavior, failures, validation, permissions, and relevant
  edge cases. Supplement unit tests with Django integration tests where actual
  ORM behavior, constraints, transactions, or routing need verification, and run
  the existing regression checks required for the change.
- Run tests and coverage through `uv run`. Record the measured scope, command,
  percentage, and result in the feature's `tasks.md`. Do not mark implementation
  complete with failing tests, coverage below 95%, or missing coverage evidence.
- Documentation-only changes require document validation rather than artificial
  unit tests. Coverage is a quality gate, not proof that regressions are impossible.
- `.coveragerc.unit` enforces the 95% report threshold for the Ninja API foundation.
  Extend its measured production scope and unit suite as features are added.
  CI integration of this gate is still pending; do not claim repository-wide
  unit coverage based on this feature's report.

## Feature planning

- Read `.spec/README.md` and the relevant project specifications before planning
  or implementing a feature.
- Plan each feature in `.spec/features/NNN-english-feature-name/`, using lowercase
  English words separated by hyphens, for example `001-feeding-reminders`.
- Start from `.spec/features/_template/`, containing `spec.md`, `plan.md`, and
  `tasks.md`. Keep the feature title in English; explanatory prose may be Portuguese.
- Describe responsibilities, dependency direction, Django integration points,
  affected contracts, and validation in the technical plan.
- Keep the feature index, specifications, and task status consistent with the
  implemented behavior and actual verification results.

## WHO methodology and scientific evidence

- Every calculation, indicator, reference comparison and health interpretation
  must have a documented scientific basis and follow the applicable WHO
  methodology and recommendations. Use official WHO publications and datasets
  as the primary source whenever WHO defines the relevant method.
- Before implementing or changing a calculation, record its source URL,
  publication/version, applicable population and age range, units, formula,
  thresholds, assumptions and limitations in the feature specification. Verify
  the actual source; do not invent formulas, reference intervals or citations.
- If WHO does not define a method for the requested calculation, explicitly
  document that absence. Use an appropriate authoritative statistical or
  scientific source and identify the result as descriptive analysis, never as
  a WHO recommendation, clinical target, diagnosis or assessment of adequacy.
  Product choices such as historical windows must be identified separately
  from evidence-based clinical rules.
- Do not infer milk intake or feeding adequacy from breastfeeding duration.
  Do not present mathematical growth extrapolations as WHO growth predictions.
  Distinguish percentile display bands from clinical z-score thresholds.
- Document outlier handling, missing data, minimum sample requirements,
  corrected age, measurement posture and unit conversion whenever applicable.
  Statistical exclusions must be visible and must not delete source records or
  silently hide observations from clinical history.
- Validate formulas, reference values, boundaries and exceptional cases against
  the cited methodology with deterministic tests. Share calculations between
  web, Android and PDF; keep clients consistent with the authoritative service.
