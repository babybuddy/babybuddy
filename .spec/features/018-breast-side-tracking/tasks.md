# 018 — Tasks

References: [specification](spec.md) and [technical plan](plan.md).

## Planning

- [x] Reunir os dois pedidos e vincular issues #1012 e #949.
- [x] Inspecionar Feeding/Pumping e registrar referência do código.
- [x] Definir requisitos propostos, aceitação e responsabilidades técnicas.
- [x] Conferir nomes em inglês e cadastrar no índice.
- [x] Inspecionar escritores, serializers, formulários e relatórios afetados.
- [x] Resolver precisão e política de escrita legada sobre volumes detalhados.
- [x] Comparar no navegador os fluxos clássicos antes de alterar o Nuxt.

## Implementation

- [x] Implementar regras, modelos, constraints e migração aditiva.
- [x] Integrar serviços, permissões, API Ninja e resumo por criança.
- [x] Integrar formulários, detalhes, histórico, timers e traduções.
- [x] Preservar compatibilidade de admin, DRF e importação/exportação.
- [x] Criar testes unitários de backend/frontend com fronteiras isoladas.
- [x] Medir pelo menos 95% de cobertura unitária do código alterado via uv run.
- [x] Validar migração SQLite/PostgreSQL e integração separadamente.
- [x] Verificar relatórios sem duplicação, contratos e regressões.
- [x] Verificar telas e estados em desktop/mobile, claro/escuro e pt-BR/inglês.
- [x] Atualizar documentação de usuário e status da feature.

## Validation evidence — 2026-11-30

- Backend novo: 11 testes unitários, 114/114 linhas (100%).
  `uv run coverage run --rcfile=.coveragerc.breast-side -m django test core.tests.test_breast_side_unit --settings=babybuddy.settings.test --noinput`
  e `uv run coverage report --rcfile=.coveragerc.breast-side`.
- Adaptadores: 47 testes unitários com mocks, linhas executáveis alteradas da feature
  com 100%; escopo/linhas em `data/breast-side-changed-lines-coverage.json`.
  Suites: breast_side_unit, dashboard_unit, workspace_unit e workspace_parity_unit.
- Frontend: 115 testes aprovados; escopo breastSide, BreastfeedingSummary, DataForm,
  ChoiceButtons, CareOverview, RecordEditor e FormField: 201/202 linhas (99,5%).
  `uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run test:coverage --prefix frontend`
  com `--coverage.include` para os sete arquivos citados; relatório frontend/coverage.
- Regressão isolada da feature sobre HEAD 344d70e6: 414 testes aprovados, via
  `uv run python manage.py test core.tests.test_breast_side_unit core.tests.test_breast_side_integration core.tests.tests_models core.tests.tests_forms api.tests api_v2.tests.test_workspace_integration api_v2.tests.test_dashboard_integration api_v2.tests.test_dashboard_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit reports.tests api_v2.tests.test_routing --settings=babybuddy.settings.test --noinput`.
  Checkout temporário separou alterações simultâneas das features 017/019; não é uma
  afirmação sobre toda a árvore compartilhada.
- SQLite e PostgreSQL 17: 9 testes de integração/migração aprovados em cada banco,
  incluindo upgrade com registros existentes, constraints, resumo e timer.
  `uv run python manage.py test core.tests.test_breast_side_integration --settings=babybuddy.settings.test --noinput`.
  PostgreSQL usou DATABASE_URL de instância descartável isolada.
- Typecheck e build Nuxt aprovados com Node 24 via uv run; build em cópia temporária
  do frontend. Avisos existentes de sourcemap e tamanho de chunks permanecem.
- Formulários clássicos de alimentação/extração comparados no navegador antes da
  alteração Nuxt: ordem, botões de criança/método, avançados, tags e salvar direto.
- Nuxt inspecionado em desktop/mobile, claro/escuro, pt-BR/inglês: última mama
  direita/desconhecida, resumo e histórico; extração 40+60=100, total-only,
  zero de um lado, erro negativo preservando o valor digitado e sem erro duplicado.
  Capturas locais em data/breast-side-preview. Dados exclusivamente fictícios.
- Documentação de usuário, especificação e índice atualizados. Nenhum deploy,
  push, migração ou conversão executados em banco real.

Validação final na árvore compartilhada: 94 testes aprovados em SQLite via
`uv run python manage.py test core.tests.test_breast_side_integration core.tests.tests_forms api_v2.tests.test_workspace_integration --settings=babybuddy.settings.test --noinput`.
`git -c core.whitespace=cr-at-eol diff --check` aprovado.
