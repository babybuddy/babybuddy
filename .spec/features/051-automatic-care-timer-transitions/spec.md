# 051 — Automatic Care Timer Transitions

- Status: draft — planning only
- Created: 2026-12-04
- Updated: 2026-12-04
- Priority: to be defined
- Code reference: `feature/release-3.0.0`, `daed2ce46f83309c117e4f43ad30fd3bacb69858`, com alterações locais preexistentes.

Related documents: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and objective

Ao iniciar alimentação ou registrar troca de fralda com sono em andamento,
encerrar automaticamente o sono. No sentido inverso, iniciar sono encerra a
alimentação em andamento. Preservar o período no histórico, sem exigir que o
cuidador finalize manualmente a atividade anterior.

O usuário solicitou apenas registro e planejamento neste estágio.

## Scope

Sono, alimentação e troca de fralda da mesma criança, com regra compartilhada
entre web e Android. Outros cronômetros, atividades personalizadas e contagens
regressivas não entram automaticamente nesta regra.

Inclui extração opcional na outra mama durante a amamentação. Amamentação e
extração podem ocorrer simultaneamente: essa combinação não deve disparar
encerramento mútuo.

## Current behavior and sources

Inspeção de código, sem reprodução em navegador ou aparelho:

- `core/models.py`: `Timer` tem criança opcional, usuário, nome e início, sem
  tipo estruturado de atividade. `stop()` apaga o timer; não salva uma atividade.
- `Timer.can_be_consumed_by()` exige autoria ou `core.delete_timer`.
- `api_v2/workspace.py`: `TimerStartInput` recebe somente `child_id` opcional;
  início e conversão são operações distintas.
- `.spec/regras.md`: conversão consome o timer e registros possuem validações
  próprias de horários, duração e sobreposição.
- Feature 026 documenta os cuidados de fralda; a troca é um registro pontual,
  não uma sessão a ser encerrada ao iniciar sono.
- Feature 003 trata contagens regressivas separadas dos cronômetros.

## Requirements

| ID    | Expected behavior                                                                                                                                                                                               |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RF-01 | Iniciar alimentação com sono ativo encerra e salva o sono da mesma criança.                                                                                                                                     |
| RF-02 | Iniciar sono com alimentação ativa encerra e salva a alimentação da mesma criança.                                                                                                                              |
| RF-03 | Confirmar uma nova troca de fralda encerra e salva o sono ativo da mesma criança.                                                                                                                               |
| RF-04 | Preservar início, dados já informados e observações da atividade encerrada; seu fim corresponde ao horário efetivo da transição.                                                                                |
| RF-05 | Encerrar a atividade anterior e efetivar a nova ação atomicamente; falhas não perdem timer, histórico ou rascunho.                                                                                              |
| RF-06 | Não modificar atividades de outra criança; não inferir tipo pelo nome traduzido do timer.                                                                                                                       |
| RF-07 | Respeitar permissões de criação de registros e consumo de timers; negar a operação inteira se faltar autorização.                                                                                               |
| RF-08 | Repetições e ações concorrentes não duplicam registros nem finalizam duas vezes a mesma sessão.                                                                                                                 |
| RF-09 | Preservar ações diretas, escolhas e atalhos, com mensagens traduzidas e sincronização entre clientes após confirmação do servidor.                                                                              |
| RF-10 | Durante a amamentação, permitir sinalizar opcionalmente extração na outra mama, identificando o lado extraído, método passivo ou ativo e volume em mL.                                                          |
| RF-11 | Amamentação e extração associada podem coexistir; registrar a extração não encerra a mamada. Não exigir extração para iniciar ou salvar amamentação.                                                            |
| RF-12 | Quando houver extração informada, preservar lado, método e volume no histórico e na edição. Volume extraído não é volume ingerido pelo bebê e não deve preencher a quantidade da mamada.                        |
| RF-13 | Apresentar entrada e exibição do volume desta extração explicitamente em mL, com números localizados. Manter a unidade canônica existente mediante conversão na fronteira, sem reinterpretar registros antigos. |

## Acceptance criteria

- [ ] Sono iniciado às 13h é salvo com fim às 14h ao iniciar alimentação às 14h.
- [ ] Alimentação iniciada às 14h é salva com fim às 14h20 ao iniciar sono às 14h20.
- [ ] Confirmar troca às 15h salva o sono ativo com fim às 15h, sem inventar duração para a troca.
- [ ] Abrir ou cancelar formulário, editar registro antigo ou falhar na validação não encerra sessões.
- [ ] Outras crianças e timers sem classificação permanecem intactos.
- [ ] Dados obrigatórios ausentes não são inventados para finalizar alimentação.
- [ ] Amamentar à esquerda e informar extração passiva de 30 mL à direita preserva ambos os cuidados sem encerrar a mamada.
- [ ] Amamentar à direita e informar extração ativa de 45 mL à esquerda preserva lado, método e volume após salvar, reabrir e editar.
- [ ] Não informar extração mantém o fluxo habitual; não cria registro de extração nem volume zero artificial.
- [ ] Extração associada não altera a última mama de amamentação e não soma seu volume ao leite ingerido.
- [ ] Validar unidade, conversão, valores inválidos e persistência sem duplicar extração no histórico ou nos relatórios.
- [ ] Permissão negada, repetição, concorrência, falha de persistência e horário anterior ao início possuem testes determinísticos.
- [ ] Novos comportamentos têm testes unitários com pelo menos 95% de cobertura das linhas de produção alteradas, incluindo código não executado; integração medida separadamente.
- [ ] Comandos via `uv run`, resultados e verificação visual registrados em `tasks.md`.

## Decisions and open questions

| Date       | Decision or open question                                                                          | Rationale / status                                                                               |
| ---------- | -------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 2026-12-04 | Apenas planejar; implementação não autorizada nesta etapa.                                         | Confirmado pelo usuário.                                                                         |
| 2026-12-04 | Extração na outra mama durante amamentação, opcional, com método passivo/ativo e quantidade em mL. | Confirmado pelo usuário; exceção explícita ao encerramento entre atividades simultâneas.         |
| 2026-12-04 | Representação da extração associada e seu encerramento ao iniciar sono.                            | Definir na implementação planejada; não supor cronômetro separado nem duração igual à mamada.    |
| 2026-12-04 | Alternância de mama durante a mesma mamada.                                                        | Definir apresentação do lado extraído sem inferir pela última mama; preservar escolha explícita. |
| 2026-12-04 | Finalizar significa salvar no histórico, não somente apagar o cronômetro.                          | Proposta para preservar o cuidado registrado.                                                    |
| 2026-12-04 | Troca de fralda também encerra alimentação ativa?                                                  | Pendente; não ampliar a regra silenciosamente.                                                   |
| 2026-12-04 | Para fralda, usar confirmação do registro como gatilho.                                            | Proposta; abrir formulário não garante que houve troca.                                          |
| 2026-12-04 | Como completar campos obrigatórios de alimentação ainda não informados?                            | Pendente; inspecionar fluxos e rascunhos web/Android antes da implementação.                     |
| 2026-12-04 | Registros retroativos devem afetar timers atuais?                                                  | Proposta: não; definir distinção entre registro histórico e ação ao vivo.                        |
| 2026-12-04 | Tratamento de múltiplos timers antigos e operação offline.                                         | Pendente; não classificar automaticamente timers legados nem prometer atomicidade offline.       |

## Outcome

Recurso registrado para planejamento. Nenhum comportamento executável alterado.
Esta é uma regra de interação do produto, sem interpretação clínica ou cálculo
de adequação de sono ou alimentação.

## Incremento autorizado em05/12/2026

A extração opcional (RF-10 a RF-13) foi autorizada separadamente para Android e
API, com implementação na [feature056](../056-simultaneous-pumping/spec.md).
As transições automáticas de sono/alimentação/fralda desta especificação continuam
no planejamento; não fazem parte da autorização desse incremento.
