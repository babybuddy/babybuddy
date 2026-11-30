# 018 — Breast Side Tracking

- Status: implemented — locally verified
- Created: 2026-11-30
- Updated: 2026-11-30
- Priority: not defined
- Code reference: `344d70e6`, with existing local changes

Documents: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and objective

Reunir em uma única feature dois pedidos selecionados pelo usuário:
registrar a última mama utilizada na amamentação, inclusive quando ambas
participaram, e registrar separadamente os volumes extraídos de cada lado.

Referências da comunidade:

- [Last breast — #1012](https://github.com/babybuddy/babybuddy/issues/1012).
- [Discrete tracking per boob for pumping — #949](https://github.com/babybuddy/babybuddy/issues/949).

Exemplos: uma mamada usa ambas as mamas e termina na direita; o histórico
preserva essa informação. Uma extração registra 40 à esquerda e 60 à direita,
com total 100 na unidade utilizada pelo registro, sem duplicar a sessão.

## Scope

- Incluído: registro, edição e apresentação da última mama; volumes de extração
  por lado e total; integração com formulários Nuxt, histórico e resumo por criança.
- Preservar registros antigos, permissões, tags, timers e contratos legados.
- Fora do escopo: recomendação de qual mama usar, avaliação da produção,
  estoque de leite, alimentação mista e cronômetros independentes por mama.
- Implementação autorizada pelo usuário em 2026-11-30, nesta conversa.

## Current behavior and sources

Inspeção estática de `core/models.py`: `Feeding.method` distingue `left breast`,
`right breast` e `both breasts`, mas não registra a última mama separadamente.
`Pumping.amount` armazena um único volume, sem divisão por lado.
Não houve reprodução no navegador nesta etapa.

Especificações relacionadas: [Nuxt Workspace Migration](../009-nuxt-workspace-migration/spec.md),
[Activity Timelines](../007-activity-timelines/spec.md) e
[Nuxt Reports](../017-nuxt-reports/spec.md).

## Requirements

| ID    | Expected behavior                                                                                                                                                                                                                                                                          |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RF-01 | Permitir informar esquerda/direita como última mama em uma mamada com ambas, sem exigir esse dado de registros existentes ou clientes legados.                                                                                                                                             |
| RF-02 | Em mamada de um único lado, usar o próprio lado como última mama; rejeitar valores incompatíveis. Não aplicar o campo a mamadeira ou outros métodos.                                                                                                                                       |
| RF-03 | Mostrar a última mama no registro e no resumo da amamentação da criança. Selecionar a mamada mais recente por término, com desempate determinístico; se ambas foram usadas sem indicação final, mostrar informação desconhecida em vez de reutilizar silenciosamente um registro anterior. |
| RF-04 | Oferecer extração com total apenas ou detalhamento por lado. No detalhamento, exigir ambos os valores, permitir zero para o lado sem extração, rejeitar negativos e exigir soma positiva. Total deve ser a soma dos lados.                                                                 |
| RF-05 | Preservar volumes totais antigos sem inventar a divisão. Não confundir ausência de informação com zero.                                                                                                                                                                                    |
| RF-06 | Exibir lados e total no histórico/detalhes; manter o total como valor agregado nos relatórios existentes, sem contar a sessão duas vezes.                                                                                                                                                  |
| RF-07 | Usar escolhas visíveis de um toque, componentes compartilhados, traduções e números no idioma ativo; verificar desktop/mobile e temas claro/escuro.                                                                                                                                        |
| RF-08 | Aplicar permissões de visualizar/adicionar/alterar atividades e acesso à criança; alterações inválidas não podem produzir gravações parciais.                                                                                                                                              |
| RF-09 | Preservar rotas e contratos DRF; expor novos campos pela API Ninja v2 com schemas tipados, sessão e proteção CSRF. Definir tratamento de escritas legadas em registros detalhados antes da implementação.                                                                                  |
| RF-10 | Edição, exclusão e inserção retroativa devem atualizar corretamente o resumo da última mama, sem confundir extração com amamentação.                                                                                                                                                       |

## Acceptance criteria

- [ ] Ambas as mamas + última direita persistem e aparecem corretamente após recarregar.
- [ ] Mamada unilateral identifica o lado; métodos incompatíveis e valores inválidos são tratados.
- [ ] Registro mais recente sem informação final não apresenta um lado antigo como atual.
- [ ] Extração 40 + 60 resulta em uma sessão de total 100; zero unilateral é válido, negativos e soma zero são rejeitados no modo detalhado.
- [ ] Registros antigos permanecem com total e lados desconhecidos; relatórios não duplicam valores.
- [ ] Edição, exclusão, empates e registros retroativos respeitam a regra de ordenação.
- [ ] Permissões, CSRF, contratos legados e preservação de dados são verificados.
- [ ] Comparação clássica e validação Nuxt em desktop/mobile e claro/escuro registradas em tasks.md.
- [ ] Testes unitários determinísticos cobrem todos os comportamentos alterados, com pelo menos 95% de cobertura de linhas do código da feature; integração medida separadamente e comandos via `uv run`.

## Decisions and open questions

| Date       | Decision or open question                                                                   | Status                                                               |
| ---------- | ------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| 2026-11-30 | Reunir última mama e extração por lado em uma feature futura.                               | Pedido do usuário.                                                   |
| 2026-11-30 | Campos opcionais para compatibilidade; total preservado para extrações antigas.             | Proposta técnica.                                                    |
| 2026-11-30 | Regras detalhadas de preenchimento, ordenação e apresentação acima.                         | Proposta para implementação; não equivalem a comportamento entregue. |
| 2026-11-30 | Precisão numérica e tratamento de atualização legada de amount quando há lados registrados. | Resolver antes de implementar, preservando contratos e consistência. |

## Implementation decisions

- `Feeding.last_breast`: nullable `left`/`right`; unilateral records are inferred
  when read and normalized when saved. Existing rows are not backfilled.
- `Pumping.left_amount`/`right_amount`: nullable FloatFields, retaining the existing
  total's binary floating-point precision. No rounding or historical conversion.
  Detailed totals use the same floating-point addition in Python and the database.
- DRF payload/response fields stay unchanged. Providing `amount` clears both side
  values, including an unchanged total; metadata-only PATCH preserves them.
  A changed legacy feeding method clears the previous last side before inference.
- Imports with an amount column and no side columns follow the same total-only
  policy. Imports with a method column and no last_breast column leave the final
  side unknown (unilateral methods are inferred). Exports include additive columns.
- Existing typed Ninja workspace form schemas carry the new fields and mode;
  dashboard children expose a typed optional breastfeeding summary. Existing
  session authentication and CSRF apply. Feeding/pumping workspace actions also
  require `core.view_child`, in addition to the action's model permission.

## Outcome

Implementação local concluída e validada. Nenhum deploy, push ou alteração de banco real.
Evidências e limitações em tasks.md.
