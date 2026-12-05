# Tasks

- [x] Ler especificações e confirmar prioridade de organização/informações úteis.
- [x] Comparar no browser painel e lista de relatórios clássicos antes da alteração.
- [x] Resumo alimentar puro, consultas com permissões e API Ninja tipada.
- [x] Resumo diário no início da visão geral; relatórios agrupados por assunto.
- [x] Relatório dedicado Foods and preferences, com filtros de período.
- [x] Destaques de frequência, nota média e quantidade; empates preservados.
- [x] PDF com métricas, destaques e tabela com cabeçalhos repetidos.
- [x] Traduções pt-BR, testes unitários, integração, typecheck e build.
- [x] Browser desktop: visão geral clara; relatório alimentar claro/escuro,
      valores, empates, amostras e rota dedicada. Gráfico existente preservado.
- [x] PDF sintético de duas páginas e tabela de estresse de quatro páginas
      renderizados e inspecionados: cabeçalhos repetidos, sem cortes em linhas.
- [ ] Inspeção visual mobile: override 390x844 da ferramenta não foi aplicado;
      screenshots permaneceram em desktop. Não alegar validação móvel concluída.

## Validation — 2026-11-30

Python: `uv run coverage run --rcfile=.coveragerc.feeding-summary manage.py test
reports.tests.test_feeding_summary_unit reports.tests.test_pdf_unit
reports.tests.test_milestone_reports_unit reports.tests.test_growth_unit
api_v2.tests.test_reports_unit api_v2.tests.test_login_language_unit
api_v2.tests.test_dashboard_unit api_v2.tests.test_insights_unit
--settings=babybuddy.settings.test`: 58 testes aprovados. Execução adicional com
`coverage run --append`, mesma configuração, suites event_history_unit,
activity_reports_unit, medication_reports_unit, measurement_units_unit e
child_reference_unit: 28 aprovados. Relatório final: **100%, 496 linhas**, escopo
explícito em `.coveragerc.feeding-summary`, sem integração na medição.

Frontend: `uv run npm exec --prefix frontend --package=node@24 -- node
frontend/node_modules/vitest/vitest.mjs run --root frontend --coverage
--coverage.include=app/components/workspace/FeedingSummary.vue
--coverage.include=app/components/workspace/ReportsWorkspace.vue
--coverage.include=app/components/workspace/CareOverview.vue`: **223 testes,
36 arquivos**, **99,21% linhas (127/128)**. FeedingSummary e CareOverview: 100%;
ReportsWorkspace: 98,46%.

Integração/regressão: `uv run manage.py test
reports.tests.test_feeding_summary_integration reports.tests.test_pdf_integration
api_v2.tests.test_reports_unit --settings=babybuddy.settings.test`: **10 aprovados**.
Typecheck aprovado; `uv run npm exec --package=node@24 -- npm --prefix frontend
run build`: aprovado. Dados de preview exclusivamente sintéticos. Sem deploy.

PDF de demonstração: `output/pdf/care-report-summary-preview.pdf`.
