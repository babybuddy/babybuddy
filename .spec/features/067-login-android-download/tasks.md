# 067 — Validation

Jatobá login-apk.MVY7z3, base 6456ca77. Implementação somente no login Nuxt. Inspeção prévia do login clássico em Chromium confirmou usuário, senha, entrada e recuperação. A tela clássica permanece inalterada.

- [x] 25 testes passaram com `uv run --frozen coverage run --rcfile=.coveragerc.unit -m django test babybuddy.tests.test_app_releases_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_login_language_unit api_v2.tests.test_routing`. Relatório restrito a api_v2/app_releases.py, api_v2/dashboard.py, babybuddy/app_releases.py e babybuddy/app_release_messages.py, 283/283 linhas (100%).
- [x] 7 testes passaram com `uv run --frozen python manage.py test babybuddy.tests.test_app_releases_integration api_v2.tests.test_dashboard_integration --noinput`, APK_TEST_PATH apontando ao APK real.
- [x] 26 testes passaram com `uv run --frozen npx vitest run tests/dashboard.test.ts tests/workspace.test.ts tests/loginLanguage.test.ts --coverage --coverage.include=app/components/workspace/LoginPanel.vue --coverage.include=app/components/CareDashboard.vue`, 100% de linhas. Typecheck aprovado.
- [x] Chromium 360×800 claro e 1280×800 escuro em português. Clique anônimo no login Nuxt baixou babybuddy-3.7.13.apk, SHA-256 47212c60aba27e26fc78d215be8bbec38c8a170869607ba243dda11911fa53e3 nos dois casos.
