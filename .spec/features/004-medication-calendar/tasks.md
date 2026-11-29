# 004 — Tarefas

Referências: [especificação](spec.md) e [plano técnico](plan.md).

## Planejamento

- [x] Registrar cadastro de remédio, frequência, até quando e como administrar.
- [x] Definir integração com tratamentos/doses da 002, sem agenda duplicada.
- [x] Detalhar confirmação com horários previsto, administrado e registrado.
- [x] Definir visões, filtros, estados, avulsos e acesso ao histórico.
- [x] Planejar fronteiras, API Ninja, concorrência, permissões e validação.
- [x] Atualizar plano de medicação, índice e visão do projeto.
- [x] Validar documentos, links, requisitos e consistência entre 002/004.

## Implementação futura

- [ ] Entregar dependências da 002: tratamentos, doses, snapshots e confirmação.
- [ ] Implementar consulta por janela, filtros, materialização limitada e paginação.
- [ ] Implementar projeção única de doses e administrações avulsas.
- [ ] Criar router/schema Ninja e testes unitários de autorização e contrato.
- [ ] Selecionar componente visual e registrar dependências/licença.
- [ ] Implementar mês/semana/dia/agenda e testes unitários JS.
- [ ] Implementar detalhes, “Dei agora”, “Já dei antes” e “Não dada”.
- [ ] Tratar versão, retry idempotente, conflito, offline e respostas fora de ordem.
- [ ] Integrar tratamento → calendário e atualização de Hoje/histórico.
- [ ] Localizar pt-BR, testar acessibilidade e reconstruir estáticos.
- [ ] Alcançar 95% de cobertura unitária Python e JS separadamente via uv.
- [ ] Executar integrações SQLite/PostgreSQL e regressões pertinentes.
- [ ] Verificar fluxo completo em celular e desktop, com fusos distintos.
- [ ] Documentar comportamento e limites efetivamente entregues.

## Evidências de validação

| Critério | Verificação prevista | Resultado |
| --- | --- | --- |
| Documentação | Links, fences, whitespace, IDs de requisitos/aceite e referências entre 002/004 | 21 documentos e 138 links locais validados; 12 requisitos/10 critérios desta feature e 16/14 da 002 conferidos |
| Diff | `git diff --check`; arquivos novos também conferidos pelo validador | Passou |
| CA-01/02 | Agenda finita, navegação, filtros, janela e paginação | Não executado |
| CA-03/04 | Estados, snapshots e três horários; relógio fake | Não executado |
| CA-05/06 | Retries/concorrência, auditoria e ausência de duplicação | Não executado |
| CA-07/08 | Fusos, validação, acesso, rede e respostas fora de ordem | Não executado |
| CA-09 | Testes JS e verificação de celular/teclado/tradução | Não executado |
| CA-10 | Cobertura unitária e regressões separadas | Não executado |

Validação documental em 2026-11-29: `uv run --no-project python -`, com validador
temporário via stdin percorrendo `.spec/**/*.md`, seguido de `git diff --check`.
Conferidos destinos dos links locais, newline final, espaços finais, pares de
fences, sequência de RF/CA, presença de spec/plan/tasks, estados e referências do
índice/projeto. Nenhum script ou código de produção foi acrescentado.

### Cobertura unitária futura

Ainda não há código de produção entregue nesta feature. Na implementação, registrar
inventário de arquivos e linhas novas/alteradas, suítes unitárias, mocks/fakes,
comandos completos via `uv run` e relatórios com mínimo de 95% em cada linguagem.
Incluir arquivos não executados e conferir exclusões de coverage. Separar resultados
de integração e E2E; não reutilizar métricas de outras features como comprovação.

## Encerramento

- [ ] Registrar implementação e limitações em `spec.md`.
- [ ] Confirmar critérios de aceite, testes passando e cobertura comprovada.
- [ ] Atualizar estado no índice somente após a entrega.

Etapa atual exclusivamente documental; nenhum dado de produção foi alterado.

## Calendar events — escopo ampliado

- [x] Registrar consultas e outros compromissos no mesmo calendário.
- [x] Atualizar escopo anterior e separar eventos próprios de doses.
- [ ] Implementar modelo/migration, permissões e casos de uso de eventos.
- [ ] Implementar API Ninja e projeção conjunta com filtros por tipo/criança.
- [ ] Criar formulário Nuxt reutilizável e ações de editar/reagendar/cancelar.
- [ ] Validar concorrência, fusos, meia-noite e ausência de impacto em doses.
- [ ] Entregar testes >=95% e revisão visual conforme CA-11 a CA-14.

Esta atualização registra requisitos e plano; eventos ainda não estão disponíveis
no sistema. Validação documental por links locais e git diff --check; não houve
alteração executável, migration ou deploy nesta atualização.
