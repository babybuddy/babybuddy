# Development and Validation

## Repository references

- [Development environment](../docs/contributing/development-environment.md).
- [Gulp commands](../docs/contributing/gulp-command-reference.md).
- [Contribution guidelines](../docs/contributing/pull-requests.md).
- [CI workflow](../.github/workflows/ci.yml).

CI declares Python 3.10 through 3.14 and Node 24. `package.json` requires npm
`^11.0.0`, although the development guide still mentions npm 10.x. Check this
discrepancy when preparing the environment; no local environment was validated
in this survey.

## Mandatory convention: uv

Use `uv` for Python versions, virtual environments, dependencies and project
command execution. Run Django, tests, linters and scripts with `uv run`.
Do not use `pip`, `pipenv`, `poetry` or Python directly in the project workflow.

Once the environment and dependencies are prepared, commands should follow this format:

```bash
uv run python manage.py check --settings=babybuddy.settings.development
uv run python manage.py test core --settings=babybuddy.settings.test
uv run black . --check --diff
```

Replace `core` with the module or test case related to the change. For functional
changes, select model, form, view, API or report tests according to the affected
behavior and complete the applicable contribution checks.

After migration, `pyproject.toml` and `uv.lock` should define dependencies,
maintained through `uv add`, `uv remove`, `uv lock` and `uv sync`. The examples
above do not establish that the environment is already prepared.

Node/npm remain responsible for JavaScript dependencies and assets; their
project commands must also run through `uv run`.

## Migration status

The repository still has `Pipfile`, and Gulp tasks invoke Pipenv internally.
There is no `pyproject.toml` or `uv.lock` in this survey. Adoption was recorded
as a convention; dependency, script and CI migration still needs implementation.

Running `uv run gulp test` without adapting those internal calls would still
use Pipenv. Migration must preserve the Python, template, formatting, style and
coverage checks, including the isolated tests in `gulpfile.config.js`.

## Mandatory unit tests and coverage

Every new or changed executable behavior must include unit tests. Use mocks or
fakes at boundaries with the database, network, external services, files, clock
and randomness as needed. Keep the implementation under test real, checking
outcomes and business rules.

Require **at least 95% line coverage of new or changed production code in each
feature**, measured using only unit tests. Include unexecuted code in the scope;
do not use a project-wide average, integration tests or artificial exclusions
to reach the target.

Cover success, errors, permissions, validation and relevant edge cases. Django
integration tests complement unit tests by checking actual ORM behavior,
constraints, transactions and routes. Run applicable regression checks and
record results and coverage in `tasks.md`, always using `uv run`.

There is a local 95% threshold in [.coveragerc.unit](../.coveragerc.unit), initially
for `api_v2` and the changed URLconf, expanded to the dashboard projection,
sandbox configuration and local import. Run only the unit suite in this measurement:

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit --settings=babybuddy.settings.test
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage report --rcfile=.coveragerc.unit
```

These commands use an environment prepared by uv with the checkout's dependencies
while migration to `pyproject.toml` remains pending. Expand the measured scope
and unit suite as new features are added. Integration of this gate into CI still
needs configuration.

The [Nuxt frontend](../frontend/README.md) has an independent Vitest suite with a
95% line threshold in `frontend/vitest.config.ts`. Also run typecheck, build and
visual inspection. The local copy does not require VM access or credentials.

The current [.coveragerc](../.coveragerc) configuration has exclusions and a set
of modules that must be reviewed before using it for unit coverage measurement.
There is no evidence of 95% unit coverage for all legacy code. An implementation
must not be marked complete without passing tests and coverage evidence for the
defined scope.

Documentation-only changes require document review and validation.
Tests and coverage reduce regression risk but do not guarantee the absence of defects.

## Existing workflow considerations

- The legacy workflow links `Pipfile` and `requirements.txt`; during migration,
  define how deployment environments obtain dependencies from the uv workflow.
- Changes in `static_src` require rebuilding and updating versioned static
  assets, per `gulp updatestatic` and the contribution guide.
- Translation changes follow the [dedicated guide](../docs/contributing/translation.md).
- New fields and schema changes require corresponding migrations.
- Record executed commands, results and actual limitations in the specification.

For the creation of this folder, the appropriate verification is to review
content, local references and the diff. This does not require initializing a
database or running the application suite.

## Dependency workflow update — 2026-11-29

The current source of truth is `pyproject.toml`, with resolution versioned in
`uv.lock`. Root `Pipfile` and `requirements.txt` have been removed. Use
`uv sync --frozen` to prepare the environment, `uv run` to execute commands and
`uv add`/`uv remove` to change dependencies. The lock supports Python 3.11–3.14;
the production image uses Python 3.13. The minimum version reflects the
project's already pinned dependencies.

In the production build, `uv sync --frozen --no-dev --no-install-project`
prepares `/opt/venv`. Only the environment and runtime libraries are carried
into the distroless stage. Gulp and CI setup also use uv; wrapping a Pipenv
command is no longer part of this workflow. Documentation requirements are
separate from the runtime.
