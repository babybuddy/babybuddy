# 052 — Tasks

References: [specification](spec.md) and [technical plan](plan.md).

## Planning

- [x] Registrar pedido e inspecionar cartão de fraldas e exibição de tags.
- [x] Definir escopo, critérios e estratégia de validação.
- [x] Inspecionar fluxo completo de catálogo, rascunho e persistência.

## Implementation

- [x] Implementação autorizada com cinco tags mais usadas e busca.
- [ ] Ler instruções do checkout Android e comparar telas reais.
- [x] Integrar seletor rápido reutilizando serialização e normalização existentes.
- [x] Testar estados, permissões, salvamento e regressões.
- [x] Medir cobertura unitária >=95% do código alterado em Docker/Jatobá.
- [ ] Validar visualmente e registrar comandos, escopo e resultados reais.

## Validation evidence

- Inspeção estática: `diaperCard()` não contém seletor de tags;
  `entryCard()` renderiza tags existentes.
- Documentação: requisitos, plano e tarefas revisados; índice atualizado.
- Servidor: `dashboard/workspace/tag_usage.py` agrega usos reais em fraldas;
  formulário e schema Ninja acrescentam `usage_count`. Sem nova rota/migração.
- Unidade: 34 testes aprovados com `uv run coverage run --rcfile=/dev/null
--data-file=/tmp/diaper-tags.coverage
--source=dashboard.workspace.tag_usage,dashboard.workspace.form_projection
-m django test api_v2.tests.test_diaper_tag_usage_unit
api_v2.tests.test_tag_categories_unit api_v2.tests.test_workspace_parity_unit
api_v2.tests.test_workspace_unit --settings=babybuddy.settings.test --noinput`.
- Cobertura unitária: helper 5/5 linhas (100%); projeção 96/98 (97,96%).
  Todas as linhas adicionadas à projeção foram exercitadas. Novo helper incluído
  em `.coveragerc.unit`; estes resultados não representam cobertura global.
- Integração separada: 3 testes aprovados com `uv run python manage.py test
api_v2.tests.test_diaper_tag_usage_integration
api_v2.tests.test_tag_categories_integration --settings=babybuddy.settings.test
--noinput`. Inclui gravação via Ninja, frequência real, exclusão e autenticação.
- Android: análise limpa, 242 testes aprovados e 58 condicionais ignorados.
  Componente novo 57/57 linhas e alterações dos stores/tela 15/15, 100% unitário.
  Black e `git diff --check` aprovados. APK debug arm64 compilado e checksum
  local/remoto conferido; não publicado ou instalado.
  detalhes em `../babybuddy-for-android/.spec/features/045-today-diaper-tags/`.
- Nenhum aparelho disponível no Jatobá; verificação visual conectada pendente.

## Completion

- [x] Registrar como draft.
- [ ] Atualizar resultado e status somente após implementação e validação.

Resultado atualizado como implementado localmente, com validação visual conectada
pendente. Não marcar conclusão completa enquanto essa verificação faltar.
