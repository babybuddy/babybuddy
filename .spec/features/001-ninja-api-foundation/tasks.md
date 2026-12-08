# 001 — Tasks

References: [specification](spec.md) and [plan](plan.md).

- [x] Record the Ninja convention and separate prefix.
- [x] Create composition, schema and liveness endpoint.
- [x] Create separate unit and routing tests.
- [x] Update dependencies and documentation.
- [x] Verify at least 95% unit coverage.
- [x] Run regressions and review the diff.

## Evidence

All commands ran with uv and dependencies from `requirements.txt`, without
Pipenv. Setup uses `--no-project --with-requirements requirements.txt` while the
checkout does not yet have `pyproject.toml`.

| Check                                  | Result                                            |
| -------------------------------------- | ------------------------------------------------- |
| New tests (`api_v2.tests`)             | 13 tests passed: 7 unit tests and 6 routing tests |
| Unit-only coverage                     | 100%, 22 statements and none missing              |
| Black on new Python files and URLconf  | 7 compliant files                                 |
| Isolated legacy password recovery test | 1 test passed                                     |
| Existing regression suite              | 571 tests passed                                  |
| Local references and whitespace        | 13 documents validated; `git diff --check` passed |

## Commands

```bash
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests --settings=babybuddy.settings.test
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit --settings=babybuddy.settings.test
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage report --rcfile=.coveragerc.unit
uv run --no-project --with black black --check api_v2 babybuddy/urls.py
uv run --no-project --with-requirements requirements.txt python manage.py test api babybuddy core dashboard reports webhooks --exclude-tag=isolate --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py test babybuddy.tests.tests_views.ViewsTestCase.test_password_reset --settings=babybuddy.settings.test
```

## Coverage scope

`api_v2/api.py`, `api_v2/health.py`, `api_v2/__init__.py` and `babybuddy/urls.py`:
100% in every file. The test package is outside the denominator. The unit suite
uses a mocked request and Ninja's lightweight client, without a database or
external services. Routing tests with the Django client are not part of this
measurement.

## Limitations

No deployment was performed. 95% unit coverage of the entire legacy system was
not measured. Full migration to uv and the CI coverage gate remain pending.
