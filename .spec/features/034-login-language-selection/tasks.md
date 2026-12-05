# 034 — Tasks

- [x] Confirmar seletor de idioma antes do login.
- [x] Implementar API, cookie e seletor.
- [x] Testes/cobertura >=95%, integração e build.
- [x] Inspeção visual e evidências.

Validação: 9 testes unitários, 77/77 linhas (100%) em api_v2.dashboard e dashboard.workspace.i18n; `uv run coverage run --rcfile=.coveragerc.login-language manage.py test api_v2.tests.test_login_language_unit api_v2.tests.test_dashboard_unit --settings=babybuddy.settings.test`. Browser: idioma antes de login e cookie persistido após reload. Frontend completo: 219 testes; typecheck/build passaram.
