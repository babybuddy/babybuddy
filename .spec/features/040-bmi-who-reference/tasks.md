# Tasks

- [x] Ler specs 019/029 e identificar ausência de referências no serviço de IMC.
- [x] Abrir tela clássica de IMC no browser; sem seletor e sem dados no preview.
- [x] Acrescentar referências existentes sem alterar séries ou medidas.
- [x] Habilitar controles já traduzidos de perfil/desligado no relatório Nuxt.
- [x] Testes, cobertura, integração, typecheck e build aprovados.
- [x] Browser desktop claro/escuro: cinco percentis visíveis, ponto calculado
      preservado, controle desligado remove curvas e perfil as restaura. Preview com
      dados fictícios. Não houve validação visual mobile nesta correção localizada.

## Validation — 2026-12-01

`uv run coverage run --source=reports.bmi_reference,reports.services
--data-file=/tmp/bmi-coverage manage.py test
reports.tests.test_bmi_reference_unit api_v2.tests.test_reports_unit
api_v2.tests.test_insights_unit api_v2.tests.test_event_history_unit
api_v2.tests.test_activity_reports_unit api_v2.tests.test_medication_reports_unit
api_v2.tests.test_measurement_units_unit api_v2.tests.test_child_reference_unit
reports.tests.test_feeding_summary_unit --settings=babybuddy.settings.test`

52 testes unitários aprovados; `uv run coverage report
--data-file=/tmp/bmi-coverage --fail-under=95`: **99% (103/104)**;
helper novo **100%**, serviço **99%**. Fronteiras de fonte/ORM mockadas.

`uv run manage.py test reports.tests.test_bmi_reference_integration
reports.tests.test_growth_unit --settings=babybuddy.settings.test`: 5 aprovados.
Integração verifica endpoint, arquivos OMS reais, referências femininas/masculinas,
perfil ausente, desligado e preservação das séries manual/calculada. Separada da
medição unitária acima.

`uv run npm exec --prefix frontend --package=node@24 -- node
frontend/node_modules/vitest/vitest.mjs run --root frontend --coverage
--coverage.include=app/components/workspace/ReportsWorkspace.vue`: 223 testes
aprovados; **98,46% de linhas (64/65)** no componente alterado.

`uv run npm exec --package=node@24 -- npm --prefix frontend run typecheck` e
`uv run npm exec --package=node@24 -- npm --prefix frontend run build`: aprovados.
Sem migrações, alterações de dados reais ou deploy nesta tarefa.
