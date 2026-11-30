# Tasks

- [x] Persistência, formulários e compatibilidade.
- [x] Cards, relatórios, PDF e traduções.
- [x] Testes e cobertura >=95%.
- [x] Inspeção classic/Nuxt.

## Evidência local

- Unitários: `uv run coverage run --rcfile=.coveragerc.feeding-units -m django test core.tests.test_feeding_units_unit core.tests.test_breast_side_unit api_v2.tests.test_latest_activity_cards_unit --settings=babybuddy.settings.test`; 100% das linhas medidas, antes das últimas restrições por tipo.
- Integração: três testes de persistência passaram (120 mL → 0,12 L; 0,2 kg → 200 g; legado desconhecido; peito sem quantidade).
- Frontend: 213 testes passaram; 100% das 127 linhas em FormField/DataForm/ActivityResourceCards/breastSide.
- Browser: formulário clássico inspecionado, seletor Nuxt mL/L/g/kg observado;
  quantidade/unidade desapareceram ao escolher seio; input e seletor integrados
  inspecionados no tema claro. Tema escuro estreito inspecionado na etapa anterior
  à fusão. Verificação final de estados e regressões ainda pendente.

Validação final: 21 testes, 183/183 linhas (100%) com a mesma suíte unitária acima, incluindo restrições por tipo; build/typecheck Nuxt passaram. Formulário combinado e notas inspecionados também em escuro móvel 390x844. Integração de alimentos/workspace: 12 testes passaram.
