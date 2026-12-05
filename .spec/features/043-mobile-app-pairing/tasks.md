# 043 — Tasks

- [x] Inspecionar sessão Flutter e contratos v2; definir vínculo revogável.
- [x] Implementar e validar troca, middleware e limites das sessões.
- [x] Testes unitários >=95%, integração e contrato HTTP móvel em Docker Jatobá.
- [x] Registrar evidências reais e limites; atualizar docs e índice.

## Evidências — 2026-12-01

Executado em Docker no host Jatobá, sem acessar dados de produção:

- `uv run coverage run --source=babybuddy.connected_sessions,babybuddy.connected_apps,api_v2.app_pairing manage.py test babybuddy.tests.test_connected_sessions_unit babybuddy.tests.test_connected_apps_unit --settings=babybuddy.settings.test --noinput`, seguido de `uv run coverage report --fail-under=95`: 16 testes, 135 linhas, 100% nos três módulos, unidades com ORM/sessão/relógio isolados.
- `uv run manage.py test api_v2.tests babybuddy.tests.tests_access_expiry babybuddy.tests.tests_caregiver --settings=babybuddy.settings.test --noinput`: 233 testes aprovados.
- `uv run manage.py test api_v2.tests.test_app_pairing_integration api_v2.tests.test_connected_apps_integration --settings=babybuddy.settings.test --noinput`, com DATABASE_URL de PostgreSQL descartável: 11 testes aprovados.
- Cliente Flutter real contra backend descartável: QR, CSRF, sessão persistida/restaurada, criação de cuidado sintético, bloqueio de gerência de conexões, revogação de uma conexão e uso independente da outra aprovados.
- Black e `git diff --check` aprovados nos arquivos entregues.

Implementação validada; implantação do backend pendente. O APK exige este endpoint.
A câmera física Android não foi testada; ver feature móvel 034.
