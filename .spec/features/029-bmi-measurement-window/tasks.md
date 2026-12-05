# 029 — Tasks

- [x] Inspecionar regras e consumidores (gráficos, API e PDF).
- [x] Implementar janela simétrica e prioridade determinística.
- [x] Expandir busca de apoio sem expandir período de saída.
- [x] Testar regras e medir cobertura.
- [x] Documentar distinção entre projeção e VIEW SQL.

## Unit evidence

`uv run coverage run --rcfile=.coveragerc.bmi-window -m django test reports.tests.test_bmi_window_unit api_v2.tests.test_insights_unit reports.tests.test_pdf_unit.BmiTests --settings=babybuddy.settings.test`

17 testes aprovados. `uv run coverage report --rcfile=.coveragerc.bmi-window`:
**61/61 linhas (100%)** em `reports.measurements` e `reports.bmi_estimates`, sem
exclusões de código novo. Testes sem banco; ORM simulado apenas no serviço.

## Integration

`DATABASE_URL=sqlite:///:memory: uv run python manage.py test reports.tests.test_bmi_window_integration api_v2.tests.test_reports_integration --settings=babybuddy.settings.test --noinput`

**6 testes aprovados**, incluindo integração do novo cálculo e regressões de relatórios. Nenhuma alteração visual ou migração;
navegador não revalidado nesta alteração de cálculo. PostgreSQL não executado.

## Delivery

Local somente. Não há VIEW SQL física nem deploy nesta entrega.
