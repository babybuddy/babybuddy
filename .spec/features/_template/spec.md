# NNN — English Feature Name

- Estado: rascunho
- Criada em: AAAA-MM-DD
- Atualizada em: AAAA-MM-DD
- Prioridade: a definir
- Referência de código: branch/commit analisado

Manter o título e o nome da pasta da feature em inglês. A descrição pode ser
escrita em português brasileiro.

Documentos relacionados: [plano técnico](plan.md) e [tarefas](tasks.md).

## Problema e objetivo

Descrever o problema observado, quem é afetado e qual resultado se espera.
Incluir um exemplo concreto do fluxo atual e do fluxo desejado.

## Escopo

- Incluído: preencher.
- Fora do escopo: preencher quando necessário para evitar ambiguidade.

## Comportamento atual e fontes

Indicar arquivos, rotas, modelos e documentação consultados. Distinguir observação
do código, comportamento reproduzido e hipótese ainda não verificada.

## Requisitos

| ID | Comportamento esperado |
| --- | --- |
| RF-01 | Substituir por um requisito concreto e verificável. |

Descrever permissões, dados de entrada, validações, erros e casos de borda
relevantes. Registrar requisitos de desempenho ou usabilidade apenas quando houver
uma necessidade e uma forma de verificação definidas.

## Critérios de aceite

- [ ] CA-01 (RF-01): dado um contexto específico, quando uma ação ocorrer, então
      um resultado observável deve acontecer.
- [ ] Acrescentar cenários de erro, acesso negado e regressão conforme a mudança.
- [ ] Todo comportamento executável criado ou alterado possui testes unitários,
      com mocks ou fakes nas dependências pertinentes.
- [ ] A cobertura de linhas do código de produção novo ou alterado é de pelo
      menos 95%, medida exclusivamente pela suíte unitária.
- [ ] Testes unitários e verificações de regressão aplicáveis passam via `uv run`,
      com comandos, escopo e resultados registrados em `tasks.md`.

## Decisões e dúvidas

| Data | Decisão ou dúvida | Justificativa / situação |
| --- | --- | --- |
| AAAA-MM-DD | Preencher | Pendente ou decisão tomada e seu motivo |

## Resultado

Preencher ao finalizar: comportamento entregue, arquivos principais, limitações
restantes e referências a commits ou PRs, se existirem. Marcar como concluída
somente quando os critérios aplicáveis tiverem sido atendidos.
