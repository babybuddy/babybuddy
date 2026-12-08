# 020 — Tasks

- [x] Inspecionar cards atuais, especificações e resumo Android.
- [x] Adicionar projeção agregada por criança, respeitando permissões e excluindo futuro.
- [x] Integrar schema Ninja aditivo e componente reutilizável nos três cards.
- [x] Traduzir mensagens e compilar catálogo pt_BR.
- [x] Testar relógio, filtros, unidades, fuso, vazio e limpeza de intervalo.
- [x] Confirmar consultas reais em banco de testes separado.
- [x] Verificar visualmente a visão geral na prévia local isolada.

## Validation evidence

- `uv run coverage run --rcfile=.coveragerc.unit --source=dashboard.activity_recency,dashboard.read_model,api_v2.dashboard,dashboard.workspace.i18n -m django test api_v2.tests.test_activity_recency_unit api_v2.tests.test_dashboard_unit --settings=babybuddy.settings.test --noinput`
- `uv run coverage report --rcfile=.coveragerc.unit`: 10 testes, **100% (126/126 linhas)** em cada arquivo medido. ORM simulado; sem cobertura de integração misturada.
- `uv run npm --prefix frontend run test:coverage -- tests/activityRecency.test.ts tests/workspace.test.ts --coverage.include=app/components/workspace/ActivityRecency.vue --coverage.include=app/components/workspace/CareOverview.vue`: 21 testes, **100% das linhas** dos dois componentes, incluindo código não executado na configuração. Relógio falso, dependências de rede simuladas.
- `uv run manage.py test api_v2.tests.test_activity_recency_integration api_v2.tests.test_dashboard_integration --settings=babybuddy.settings.test --noinput`: 4 testes passaram. Inclui duas crianças, 503 registros, horário futuro, filtro de criança e três consultas agregadas; autenticação/CSRF e permissões legadas. Medição separada da cobertura unitária.
- `uv run npm --prefix frontend run typecheck`: passou; aviso do Nuxt sobre Node 20 local fora da faixa suportada.
- `uv run manage.py compilemessages -l pt_BR --settings=babybuddy.settings.test`: passou.
- Formatação com Black/Prettier; diff check restrito aos arquivos desta feature.
  O diff check global encontra CRLF/espaços nas alterações preexistentes em core,
  que não foram modificadas nesta tarefa.

## Browser inspection

Prévia isolada em 127.0.0.1:3005 com cópia SQLite temporária; servidores existentes
preservados. Inspecionada a visão geral com registros e visão conjunta: desktop
escuro e celular 390×844 em escuro/claro. Texto, datas e cards sem corte horizontal.
O instante aparece no fuso America/Sao_Paulo; o tempo usa “há 1 dia”, e não “ontem”,
para não confundir duração com data de calendário. Viewport e preferência de tema
restaurados após a inspeção. Estados vazios, mudança de criança e passagem do tempo
cobertos por unitários; não foi inspecionada toda a aplicação nem alterado o tema.

## Completion

Implementado e validado localmente. Nenhum deploy, push, migração ou escrita no
banco do usuário. A funcionalidade cobre alimentação, sono e fraldas; o card de
quantidade total continua sendo apenas um agregado do dia.

## Profile intervals and daily targets — 2026-11-30

- [x] Persistir intervalo de alimentação e modalidade de fraldas no Child.
- [x] Permitir Desativado / Intervalo / Meta diária, com apenas um valor ativo.
- [x] Converter meta em 1440 / trocas por dia; 8 corresponde a 180 minutos.
- [x] Validadores positivos, restrições de banco e migração 0047 aditiva.
- [x] Cores do tempo em três estados, com rótulos textuais e variantes de tema.
- [x] Testar salvamento, troca de modalidade, desativação e permissões.

### Validation

- `uv run coverage run --rcfile=.coveragerc.unit --source=core.child_interval_forms,core.models,core.forms,core.migrations.0047_child_activity_intervals,dashboard.read_model,api_v2.dashboard,dashboard.workspace.i18n -m django test api_v2.tests.test_child_intervals_unit api_v2.tests.test_dashboard_unit --settings=babybuddy.settings.test --noinput`: 12 testes passaram.
- `uv run coverage report --rcfile=.coveragerc.unit --include='*/child_interval_forms.py,*/0047_child_activity_intervals.py,*/read_model.py,*/api_v2/dashboard.py,*/workspace/i18n.py'`: **145/145 linhas, 100%**. Declarações alteradas em Child/ChildForm conferidas separadamente com Coverage.analysis2 e AST: **5/5 e 2/2**, respectivamente. Nenhuma linha nova executável omitida; o restante desses dois arquivos contém alterações de outras features e não integra esta medição.
- `uv run npm exec --yes --package=node@24 --package=npm@11 -- npm --prefix frontend run test:coverage -- tests/activityRecency.test.ts tests/workspace.test.ts tests/breastSide.test.ts tests/workspaceParity.test.ts tests/noteAttachments.test.ts tests/measurementUnits.test.ts tests/profileUnitLabels.test.ts --coverage.include=app/lib/activityRecency.ts --coverage.include=app/components/workspace/ActivityRecency.vue --coverage.include=app/components/workspace/CareOverview.vue --coverage.include=app/components/workspace/DataForm.vue --coverage.exclude='**/node_modules/**'`: **57 testes, 130/130 linhas (100%)**. JSON confirma inclusão do módulo activityRecency.ts, com 100% de branches. A seleção inicial menor deixou DataForm em 75%; adicionadas suas suítes de regressão existentes, sem excluir código.
- `uv run manage.py test api_v2.tests.test_child_intervals_integration api_v2.tests.test_workspace_integration api_v2.tests.test_dashboard_integration --settings=babybuddy.settings.test --noinput`: **17 testes passaram**, medidos separadamente. Persistência real, mudança de modo, atualização atômica, ausência de autorização, sessão e restrições.
- `uv run npm exec --yes --package=node@24 --package=npm@11 -- npm --prefix frontend run typecheck`: passou com Node 24.
- `uv run manage.py makemigrations --check --dry-run --settings=babybuddy.settings.test`: nenhuma mudança pendente.
- Catálogo pt_BR recompilado; formatação Black/Prettier aplicada aos arquivos novos.

### Visual comparison and verification

Perfil clássico aberto em 127.0.0.1:8001/children/.../edit/: nome, sobrenome,
data/hora de nascimento, due date, foto e envio. Ordem dos campos existentes e
fluxo de edição preservados, com configurações opcionais acrescentadas.

Prévia independente 3005/8005; migração aplicada **somente à cópia SQLite em /tmp**.
Criança fictícia Interval Example: alimentação de 180 minutos e meta de 8 fraldas
salvas pela interface. Retorno aos detalhes confirmou 180 e 8; reabrir edição
restaurou a escolha. Visão geral confirmou amarelo para alimentação, verde normal
para sono sem limite e vermelho para fraldas acima de 3 horas. Conferidos desktop
claro/escuro e mobile 390×844 claro/escuro. Perfil mobile: seleção Meta diária e
Intervalo de tempo, campo apropriado, ajuda, destaque da opção e ações Salvar/Cancelar.

A inspeção detectou e corrigiu tamanho herdado de strong no card e seletor CSS
da variante amarela escura. Layout final sem corte horizontal. Apenas tokens locais
do componente foram acrescentados; nenhum token global foi alterado. Não se afirma
uma auditoria completa das demais telas. Viewport e tema restaurados.

Extensão concluída localmente. Banco existente preservado; migração de produção e
deploy não realizados. Android continua usando sua configuração local até uma
integração futura; esta tarefa alterou o perfil e os cards da aplicação web.
