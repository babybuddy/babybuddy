# 033 — Tasks

- [x] Ler contratos, especificações e confirmar web + Android.
- [x] Histórico de conquistas, relatório e PDF com permissões.
- [x] Visão geral web e Android.
- [x] Testes unitários >=95%, regressões e integração.
- [x] Inspeção visual web, Android e PDF.
- [x] Evidências e artefatos finais.

## Validation — 2026-11-30

Python (53 testes unitários aprovados):

```sh
uv run coverage run --rcfile=.coveragerc.milestone-reports -m django test reports.tests.test_milestone_reports_unit reports.tests.test_pdf_unit reports.tests.test_growth_unit api_v2.tests.test_insights_unit api_v2.tests.test_reports_unit api_v2.tests.test_activity_reports_unit api_v2.tests.test_medication_reports_unit api_v2.tests.test_report_figures_unit --settings=babybuddy.settings.test --noinput
uv run coverage report --rcfile=.coveragerc.milestone-reports
```

375/378 linhas = 99,21%. reports.milestones, catálogo, API reports, PDF queries,
domain e render 100%; services96%, únicas linhas não cobertas são preexistentes
105/107/111. Novos arquivos incluídos integralmente; mocks no ORM/clock/bordas.
Logs de falhas PDF são cenários simulados esperados, testes aprovados.

Integração separada: seis testes aprovados de histórico/marcos/PDF; após tipar
`FigureOutput.milestones`, integração específica repetida (1 aprovado), verificando
campo serializado, fontes, marco antigo, período, criança e permissões.

```sh
uv run manage.py test reports.tests.test_milestone_reports_integration reports.tests.test_pdf_integration api_v2.tests.test_milestones_integration --settings=babybuddy.settings.test --noinput
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm --prefix frontend run test:coverage -- tests/milestoneSummary.test.ts tests/reports.test.ts tests/reportExport.test.ts tests/overviewSummary.test.ts --coverage.include=app/components/workspace/MilestoneSummary.vue --coverage.include=app/components/charts/MilestoneReport.vue --coverage.reporter=text
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm --prefix frontend run typecheck
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm --prefix frontend run build
```

Vue: 24 testes aprovados, 19/19 linhas e 16/16 branches nos dois novos componentes.
Inclui contexto, erro/retry, vazio, recolher, histórico/filtro, roteamento do
relatório e exportação com fonte. Typecheck/build Node24 aprovados. Diff-check passou.

## Visual checks

Prévia web isolada 3021/8021, banco temporário sintético (nenhum dado familiar):

- Visão geral desktop claro e celular390x844 escuro: pendentes, vencidos em
  vermelho com texto, lista rolável, links e cabeçalho recolhível.
- Sem criança: instrução explícita. Seleção Second Baby atualizou o resumo.
- Relatório: categoria Marcos, filtros e exportação; histórico dedicado
  conferido no celular escuro com três conquistas, datas e fontes.
- Ajuste após inspeção: usar histórico de conquistas em vez das estatísticas
  genéricas de medidas. Campo tipado acrescentado à API e testado no HTTP real.
- Tema/viewport restaurados ao terminar; nenhuma alteração de tokens globais.
- PDF WeasyPrint renderizado via pdftoppm e inspecionado: texto português,
  gráfico, todas as conquistas e referências legíveis. Artefato sintético final
  `output/pdf/milestone-report-preview.pdf`, uma página, snapshot de90dias.
  Teste adicional garante mais de cinco conquistas sem truncamento e sem horário inferido.

Android: feature019 no repositório irmão; Docker exclusivo Jatobá,
103 testes aprovados/17 opcionais pulados, novo componente42/42 linhas100%,
prévias claro/escuro390x844 inspecionadas. APK0.8.1+15 gerado e assinatura preservada.
Download LAN HTTP200. Sem dispositivo físico e sem deploy web nesta tarefa.
