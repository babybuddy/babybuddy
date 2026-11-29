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

A etapa inicial foi exclusivamente documental; nenhum dado de produção foi alterado.

## Calendar events — escopo ampliado

- [x] Registrar consultas e outros compromissos no mesmo calendário.
- [x] Atualizar escopo anterior e separar eventos próprios de doses.
- [ ] Implementar modelo/migration, permissões e casos de uso de eventos.
- [ ] Implementar API Ninja e projeção conjunta com filtros por tipo/criança.
- [ ] Criar formulário Nuxt reutilizável e ações de editar/reagendar/cancelar.
- [ ] Validar concorrência, fusos, meia-noite e ausência de impacto em doses.
- [ ] Entregar testes >=95% e revisão visual conforme CA-11 a CA-14.

A atualização inicial registrou requisitos e plano; eventos ainda não estavam disponíveis
no sistema. Validação documental por links locais e git diff --check; não houve
alteração executável, migration ou deploy nesta atualização.

## Upcoming care — implementação e validação em 29/11/2026

- [x] Eventos persistentes com cadastro, edição, cancelamento e campos traduzidos.
- [x] Tratamentos persistentes com início/fim, frequência exclusiva e instruções.
- [x] Resumo dos próximos 3 dias na Visão geral: janela móvel de 72h no servidor.
- [x] Filtro por criança, ordenação, permissões distintas, estados vazio/erro/retry.
- [x] Componentes reutilizados, inclusão rápida, ícones e traduções novas.
- [x] Testes, cobertura, build, typecheck e implantação no k3s de teste.
- [ ] Completar grade de calendário, confirmação de doses e demais critérios acima.

### Evidência automatizada

Python: 61 testes unitários sem banco, rede ou relógio real; **960/960 linhas,
100%** no escopo ampliado de .coveragerc.unit. Inclui todos os módulos novos de
produção (careplans.models, careplans.forms, careplans.queries, api_v2.upcoming)
e módulos alterados do catálogo, i18n e composição da API.
Migrations são verificadas pela integração ORM e aplicação no SQLite de teste,
não usadas para elevar a cobertura unitária.

    uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit careplans.tests.test_unit --settings=babybuddy.settings.test --verbosity=0
    uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
    uv run --no-project --with-requirements requirements.txt python manage.py test careplans api_v2 --settings=babybuddy.settings.test --verbosity=0

Último comando: 76 testes de regressão, unidades e integração; sem medição de
cobertura combinada. Exercita criação/edição/cancelamento, janela futura, criança,
sessão, contratos e a suíte preexistente da API. PostgreSQL não testado nesta etapa.

Frontend: **65 testes**, **926/931 linhas (99,46%)**. UpcomingCare tem 100%;
todos os arquivos executáveis medidos atingem >=95%. Inclui arquivos de app não
importados nos testes. Testes de troca de criança, refresh, erro/retry, datas,
conteúdo e estados vazios; regressão do shell com a nova chamada de agenda.

    docker --context jatoba-docker build --target frontend-check -f deploy/k3s/Dockerfile -t babybuddy-frontend-check:calendar1 .

O target executou uv run --no-project npm exec -- nuxt generate,
uv run --no-project npm run test:coverage e uv run --no-project npm run typecheck.
Build e typecheck passaram. Relatórios ignorados pelo Git em
data/k3s-test/calendar-unit.log, calendar-final-regression.log,
calendar-frontend-check.log e calendar-frontend-coverage.json.

### Revisão visual e dados

Inspecionado o formulário clássico /medication/add/ no navegador: criança,
data/hora, nome, quantidade, unidade por botões e campos avançados. Mantido o
registro avulso; o tratamento novo usa o editor compartilhado e escolhas visíveis.

Verificados: Visão geral com um evento e três doses fictícias (datas 29/11,
30/11 e 01/12), links de detalhe, formulário de evento, tratamento e rótulos;
desktop claro/escuro e viewport de 390x844. No celular, cartões empilhados,
botões de salvar acessíveis e unidades por botões. Estado vazio conferido após
remover exclusivamente as fixtures de QA. Tema anterior e viewport restaurados.
Não equivale a revisão de todos os fluxos/estados de medicação.

Implantação restrita ao namespace babybuddy-test; nenhuma alteração de produção.
Backup SQLite online e mídia em data/k3s-test/calendar-backup antes das migrations.
Comparação posterior preservou integralmente as 19 tabelas core e hashes de mídia;
evidência data/k3s-test/calendar-preservation.json. Nenhuma fixture ficou cadastrada.

Imagens finais, fixadas por digest em deploy/k3s/kustomization.yaml:
- Backend 20261129-calendar2: sha256:c50cf76b895d2a18cf9daf84c349a00d422409ad433cef22a15cbf4d11e10f96.
- Frontend 20261129-calendar1: sha256:b8b19cee4e1ae1e4c4c39819c62a5c9b3d4b02ec157b4c8eb76c3e5e125431fd.

Rollout concluído e acesso local HTTP 200. Não houve push Git.

## Calendar and dose confirmation — 29/11/2026

- [x] Calendário mensal de 42 dias após Visão geral, navegação entre meses,
  agenda do dia, eventos que atravessam datas e doses previstas/confirmadas.
- [x] Medicações abre próximas doses, Novo tratamento e aba Histórico; removidos
  atalhos legados de criação avulsa. Histórico anterior continua acessível.
- [x] Visão geral mostra eventos nas próximas 72 horas e medicações apenas hoje.
- [x] Dei agora / Já dei antes reutilizados nas três telas; horário efetivo,
  confirmação explícita de antecipação, retentativa idempotente e proteção contra
  prescrição desatualizada, duplicação e exclusão de registros vinculados.
- [x] Foto, nome e nascimento movidos para ChildSelector/ChildIdentity no cabeçalho,
  com seleção, acesso ao perfil, Escape, clique externo e tradução.
- [x] Migração aditiva 0004_doseadministration aplicada somente em babybuddy-test.

### Verificação automatizada

Unidades Python: 71 testes; 1121/1121 linhas (100%) no escopo de
.coveragerc.unit, incluindo careplans.administrations e careplans.queries.
Cada módulo medido alcançou 100%. Comandos:

```sh
uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit careplans.tests.test_unit careplans.tests.test_calendar_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
uv run --no-project --with-requirements requirements.txt python manage.py test careplans api_v2 --settings=babybuddy.settings.test --verbosity=0
docker --context jatoba-docker build --target frontend-check -f deploy/k3s/Dockerfile -t babybuddy-frontend-check:calendar-confirm .
```

Regressão/integração: 90 testes aprovados, sem usar sua cobertura para o gate
unitário. Inclui rollback atômico, snapshot persistido, permissões e cancelamento.
Frontend: 71 testes aprovados, 99,52% de linhas; todos os arquivos executáveis
alterados >=95%. Componentes novos e calendar.ts: 100%; WorkspaceShell 96,55%,
WorkspaceSidebar 95,45%, QuickAddMenu 96,55%. Build Nuxt e typecheck aprovados.
Mudanças finais de CSS e catálogo gettext verificadas por build e msgfmt --check;
sem alteração de lógica após essas suítes. Logs em data/k3s-test/calendar-confirm-*.

### Verificação visual e preservação

Comparação clássica de /medication/add/ registrada na entrega anterior;
inspecionada também a tela Nuxt anterior com os dois cartões de atalhos antes
substituí-la. No navegador: seletor com nome/nascimento, escolha de criança,
agenda com evento e dose fictícios, navegação novembro/dezembro e Hoje,
confirmação de dose fictícia com horário real visível e aba Histórico com o
registro criado. Visão geral conferida com apenas doses de hoje e eventos futuros.
Calendário, visão geral e seletor revisados em celular 390x844, claro/escuro;
cabeçalho ajustado para acomodar nome completo e nascimento sem altura fixa.
Não representa revisão de todas as telas antigas nem teste concorrente PostgreSQL.

Fixture isolada QA criada para validação; removida ao terminar. Nenhuma dose da
criança real foi confirmada. Backup anterior em calendar-confirm-backup; comparação
posterior integral das 19 tabelas core e duas careplans existentes e hashes da
mídia aprovada. DoseAdministration ficou vazia após limpeza de QA. Evidência:
data/k3s-test/calendar-confirm-preservation.json. Produção não foi alterada.

Push de imagens somente para registry de teste; digests finais fixados em
 deploy/k3s/kustomization.yaml. Sem push Git. Push/notificações, revisão auditada de
prescrições, correção de doses e demais visões continuam pendentes conforme spec.

Revisão final: seletor aberto no desktop com foto/nome/nascimento e Ver perfil;
no celular, cabeçalho acomoda identidade completa sem corte. Tema Claro e viewport
original restaurados. Captura: data/k3s-test/child-selector-final.jpg.
Rollout final concluído, dois containers prontos e acesso HTTP 200.
