# Tasks

- [x] Consultar issues e inspecionar formulário clássico antes de alterar Nuxt.
- [x] Implementar catálogo, porções com unidades, notas e apresentação.
- [x] Busca por trecho sem acentos e cinco atalhos classificados por criança.
- [x] Traduções e testes unitários >=95%.
- [x] Integração e inspeção visual.

Validação em 2026-11-30:

- `uv run coverage run --rcfile=.coveragerc.food-catalog manage.py test core.tests.test_food_catalog_unit core.tests.test_feeding_units_unit --settings=babybuddy.settings.test`
  e `uv run coverage report --rcfile=.coveragerc.food-catalog`: 12 testes,
  152/152 linhas (100%), incluindo ranking, consulta mockada e persistência mockada.
- `uv run npm exec --prefix frontend --package=node@24 -- node frontend/node_modules/vitest/vitest.mjs run --root frontend --coverage --coverage.include=app/components/workspace/FoodPortions.vue`:
  219 testes/35 arquivos; componente 36/36 linhas (100%).
- `uv run manage.py test core.tests.test_food_catalog_integration api_v2.tests.test_workspace_integration --settings=babybuddy.settings.test`: 12 testes passaram.
- Typecheck Nuxt passou, executado por `uv run npm exec` com Node 24.
- Browser: formulário clássico comparado; Nuxt com várias porções, unidades,
  notas independentes, edição e detalhes sem JSON; claro desktop e escuro móvel
  390x844. Busca/atalhos conferidos em claro desktop: Maçã antes de Iogurte
  com frequência igual e nota maior, filtro `ma`, seleção por Enter e inclusão
  de Caju sem correspondência. Limite cinco e isolamento por criança cobertos
  por testes. A busca nova ainda não foi inspecionada em escuro/móvel.

Após formatação final: suíte frontend novamente 219/219; teste isolado de FoodPortions com a mesma opção de cobertura: 67/68 linhas (98,52%), acima da meta de 95%. Catálogo Python permanece 152/152 (100%).
