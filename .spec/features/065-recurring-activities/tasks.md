# 065 — Tasks

[Specification](spec.md) · [Technical plan](plan.md)

- [x] Confirmar o escopo de atividades personalizadas e preservar o início avulso.
- [x] Implementar agenda semanal por criança, horário, pausa, próxima ocorrência, início e opção de pular no catálogo.
- [x] Validar regras, permissões, contratos, migração e repetição sequencial da mesma decisão por dois cuidadores.
- [ ] Inspecionar visualmente o catálogo em navegador e testar concorrência real em PostgreSQL.

## Local validation

Em 2026-12-20, com DJANGO_SETTINGS_MODULE=babybuddy.settings.test e SQLite em memória.

- 37 testes unitários passaram com `uv run --frozen coverage run --rcfile=.coveragerc.unit -m django test custom_activities.tests.test_{domain,models,services,schedules} api_v2.tests.test_custom_activities_unit`. O relatório `uv run --frozen coverage report --rcfile=.coveragerc.unit --include='custom_activities/schedules.py,custom_activities/models.py,custom_activities/migrations/0002*,api_v2/custom_activities.py'` mediu 287/288 linhas (99,65%), com 98% ou mais por arquivo. Os pacotes já estão no escopo da configuração.
- 10 testes de integração passaram separadamente com `uv run --frozen python manage.py test custom_activities.tests.test_integration api_v2.tests.test_custom_activities_integration --noinput`.
- Em frontend, 20 testes passaram com `uv run --frozen npx vitest run tests/{weeklyActivity,customActivities}.test.ts --coverage --coverage.include='app/components/custom-activities/WeeklyActivity.vue' --coverage.include='app/components/workspace/CustomActivitiesWorkspace.vue' --coverage.reportsDirectory=/tmp/bb65cov`. Cobertura de linhas de 98,30% (174/177). O typecheck não exibiu erros, mas o Nuxt alertou sobre Node 20.19.2 fora da faixa suportada.
- Catálogos pt e pt_BR validados por msgfmt -c com avisos de metadados ausentes. Sem publicação ou migração de banco persistente.
