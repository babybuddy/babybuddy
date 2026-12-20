# 066 — Tasks

[Specification](spec.md) · [Technical plan](plan.md)

- [x] Reutilizar as revisões, permissões e respostas das atividades personalizadas.
- [x] Permitir adicionar, visualizar, marcar e remover tarefas e consultar o histórico.
- [x] Testar progresso, restauração local, conclusão parcial, validação e isolamento por realização.
- [ ] Revisar a apresentação em navegador. A verificação do frontend foi em happy-dom.

## Validation — 2026-12-20

Django com babybuddy.settings.test, SQLite em memória. O escopo da configuração unitária já inclui ambos os pacotes.

- 38 testes unitários passaram com `uv run --frozen coverage run --rcfile=.coveragerc.unit -m django test custom_activities.tests.test_{domain,models,services,schedules} api_v2.tests.test_custom_activities_unit`. O comando `uv run --frozen coverage report --rcfile=.coveragerc.unit --include='custom_activities/domain.py,api_v2/custom_activities.py'` mediu 100% (264/264).
- 11 testes de integração separados passaram com `uv run --frozen python manage.py test api_v2.tests.test_custom_activities_integration custom_activities.tests.test_integration --noinput`.
- Em frontend, 22 testes passaram com `uv run --frozen npx vitest run tests/customActivities.test.ts tests/weeklyActivity.test.ts --coverage --coverage.include='app/components/custom-activities/Activity{Answers,FieldsEditor,RecordCard}.vue' --coverage.include=app/lib/customActivities.ts --coverage.reportsDirectory=/tmp/bb66cov`. Cobertura de linhas de 99,03% (103/104). Typecheck sem erros, com aviso do Nuxt sobre a versão local do Node. Catálogos pt e pt_BR validados com msgfmt -c, com avisos de cabeçalho.
