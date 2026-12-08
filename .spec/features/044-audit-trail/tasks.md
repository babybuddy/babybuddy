# 044 — Tasks

References: [specification](spec.md) and [technical plan](plan.md).

## Planning and implementation

- [x] Inspecionar especificações, autenticação, sinais, importadores e gravações bulk.
- [x] Confirmar escopo de alterações, login/logout e aplicativos com o usuário.
- [x] Modelo aditivo, registry explícito, comparação pura e contexto de execução.
- [x] Capturar saves, deletes, relações, acesso e ciclo de vida dos aplicativos.
- [x] Integrar updates condicionais sem remover versão, idempotência ou F expressions.
- [x] API GET administrativa, filtros/paginação e cache desabilitado.
- [x] Tela Nuxt, navegação, ícone compartilhado, traduções e valores localizados.
- [x] Testes unitários, integração, upgrade, regressões, tipos e build.
- [x] Inspeção desktop/mobile, claro/escuro e documentação de limites.

## Unit coverage

Medição exclusivamente unitária; integração não foi utilizada para atingir a meta.
Python 3.14.3 local, Django 5.2.17. Node 24/npm 11 em
`/tmp/babybuddy-pr1202-tools/node_modules/.bin` no PATH para comandos npm via uv.

```sh
DATABASE_URL=sqlite:///:memory: uv run coverage run --rcfile=.coveragerc.unit --source=audit,api_v2.audit,api_v2.api,api.authentication,babybuddy.connected_sessions,babybuddy.settings.base,countdowns.services,custom_activities.services,core.measurement_conversion,dashboard.workspace.i18n -m django test audit.tests.test_unit audit.tests.test_adapters_unit babybuddy.tests.test_connected_apps_unit countdowns.tests.test_unit custom_activities.tests.test_services api_v2.tests.test_measurement_units_unit --settings=babybuddy.settings.test --noinput
uv run coverage report --rcfile=.coveragerc.unit
uv run coverage json --rcfile=.coveragerc.unit -o output/audit-validation/backend-unit-coverage.json
```

Resultado final: **61 testes aprovados; 611/611 linhas (100%)** nos módulos da
feature e adapters medidos, incluindo migração, registry, rótulos, composição API,
autenticação, sessões pareadas, serviços bulk e catálogo i18n.

`babybuddy/settings/base.py` foi incluído adicionalmente: **82/111 linhas (74%)**
do arquivo completo, por branches preexistentes de configurações não exercitadas
por esta suíte. As alterações desta feature são duas declarações nas listas de
apps/middleware carregadas nos testes. Não foram modificados os branches sem
cobertura. O relatório ampliado soma 693/722 (**95,98%**); esse agregado não é usado
para esconder a cobertura dos módulos novos, que individualmente têm 100%.

Mocks/fakes no ORM, transações, autenticação externa ao adapter, relógio/contexto
de requisição; comparação, serialização, autorização, projeção e adapters reais.
A suíte existente de serviços substitui o novo adapter de persistência no seu
limite; o adapter tem suíte própria e integração real, sem mock da unidade testada.

```sh
uv run npm --prefix frontend run test:coverage -- --coverage.include=app/lib/audit.ts --coverage.include=app/components/workspace/AuditWorkspace.vue --coverage.include=app/components/workspace/WorkspaceShell.vue --coverage.include=app/components/workspace/WorkspaceSidebar.vue --coverage.include=app/components/ActivityIcon.vue
```

Suíte completa frontend: **231 testes aprovados**. Medição final: **98,70%** de
linhas nos cinco arquivos. `AuditWorkspace.vue`, `audit.ts`, `ActivityIcon.vue`
e `WorkspaceSidebar.vue`: **100%**; `WorkspaceShell.vue`: **96,66%**. Arquivos não
executados incluídos por coverage.include; sem uso de browser/E2E na cobertura.
Relatórios locais: `frontend/coverage/coverage-summary.json` e
`output/audit-validation/frontend-unit.log`.

## Integration and regression

- `DATABASE_URL=sqlite:///:memory: uv run python manage.py test
--settings=babybuddy.settings.test --noinput`: **1.055 testes, OK, 1 skip**.
  Log: `output/audit-validation/regression.log`. Executado antes do último ajuste
  de apresentação de choices; esse ajuste foi verificado pelas suítes finais
  unitárias/frontend e pelos 22 testes abaixo.
- `DATABASE_URL=sqlite:///:memory: uv run python manage.py test
audit.tests.test_integration audit.tests.test_upgrade
api_v2.tests.test_routing api_v2.tests.test_app_pairing_integration
--settings=babybuddy.settings.test --noinput`: **22 aprovados** após os ajustes.
- Validado: criação/edição parcial/no-op/exclusão/cascata, permanência de IDs,
  rollback de dados e trilha, falha de escrita de auditoria, updates condicionais,
  F expressions, etiquetas/grupos, login/logout/falha, ciclo de apps, token de app
  como autor, sessão pareada, filtros, paginação, permissões e ausência de segredos.
- Upgrade via MigrationExecutor: remover apenas a migração de audit em banco
  descartável, inserir criança com modelos históricos, aplicar a migração,
  verificar preservação e ausência de histórico inventado; edição seguinte
  gera evento correto.
- SQLite em memória e fixture SQLite isolado testados. PostgreSQL não foi
  executado nesta sessão; somente APIs portáveis do ORM foram utilizadas.
- `uv run python manage.py makemigrations --check --dry-run
--settings=babybuddy.settings.test`: **No changes detected**.
- `uv run black --check` nos 28 arquivos Python da feature/adapters/testes:
  aprovado. `git diff --check`: aprovado.
- `uv run python manage.py compilemessages -l pt_BR --ignore=.venv
--settings=babybuddy.settings.test`: aprovado.
- `uv run npm --prefix output/audit-validation/frontend run typecheck` e
  `run build`: aprovados na cópia isolada dos fontes, incluindo alterações finais.
  Aviso preexistente de depreciação de css.devSourcemap. Build log:
  `output/audit-validation/frontend-build.log`.
- Links relativos dos quatro novos documentos validados por script via `uv run`.

## Browser inspection

Não há tela clássica de auditoria para migrar. Foi criada uma tela nova com os
componentes/tokens existentes; nenhum token global de tema foi alterado.

Prévia com dados fictícios em `output/audit-validation/preview.sqlite3`, backend
8024 e cópia isolada do frontend em 3024. O servidor preexistente em 3021 foi
preservado. Servidores temporários encerrados após a inspeção.

- Desktop claro: menu administrativo/ícone, rótulos, filtros, lista e detalhe
  de edição com valores antes/depois; controles da paginação desabilitados.
- Desktop escuro: mesma tela com detalhe aberto, textos, bordas e botões legíveis.
- Mobile 390×844 escuro: formulário em uma coluna, checkbox ajustado, detalhe
  antes/depois empilhado e paginação sem transbordamento horizontal.
- Mobile claro: filtros e resultado vazio ao buscar ID inexistente.
- Carregamento observado; backend temporário indisponível produziu erro/retry;
  após reinício, botão Tentar novamente recuperou a lista.
- Tema claro salvo persistiu após recarga. Viewport e opção Sistema restaurados.
- Identificado e corrigido rótulo User ausente no catálogo, checkbox grande e
  filtro de recurso técnico: agora dropdown com nomes traduzidos.
- Tradução adicional de choices e ajuste de texto Record created validados por
  testes após inspeção; não se afirma nova inspeção de cada enum de cada modelo.

## Completion and limits

Concluído localmente; sem commit/push, publicação ou implantação. Nenhum dado do banco da família foi alterado. Testes e prévia usaram bancos
descartáveis; a geração inicial de migração pode consultar o histórico de
migrações do banco configurado, sem aplicar alterações. Captura futura exige instalar a migração.
Sem histórico retroativo, restauração de versões ou expurgo automático. SQL externo,
bulk APIs arbitrárias, fixtures raw, tabelas derivadas e metadados de infraestrutura
não recebem garantia de captura; ver spec e guia. Não há garantia de inviolabilidade
contra acesso direto ao banco. Atomicidade fora de requests mutantes requer
transação explícita pelo chamador.
