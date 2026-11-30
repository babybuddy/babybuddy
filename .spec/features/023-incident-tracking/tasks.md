# 023 — Tasks

Referências: [specification](spec.md), [plan](plan.md).

## Planning

- [x] Inspecionar especificações e pontos de integração existentes.
- [x] Registrar requisitos e arquitetura.
- [x] Incluir intensidade conforme resposta do usuário: leve, moderada e intensa.

## Implementation

- [x] Modelos IncidentType/Incident, migração aditiva 0049 e cinco situações iniciais.
- [x] Formulários, permissões e recursos dos handlers Ninja existentes.
- [x] Navegação Nuxt, ícones, histórico e traduções pt-BR.
- [x] Testes unitários e integração separados.
- [x] Cobertura unitária >=95% do escopo entregue.
- [x] Verificação visual em navegador.
- [x] Documentação e status final.

## Validation evidence

Base `344d70e6`, com alterações locais preexistentes preservadas.

### Unit coverage

Comando final reproduzível:

```sh
uv run coverage run --rcfile=.coveragerc.incidents -m django test api_v2.tests.test_incidents_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_workspace_unit --settings=babybuddy.settings.test
uv run coverage report --rcfile=.coveragerc.incidents
```

36 testes aprovados. Escopo: `core.incident_models`, `core.incident_forms`,
`core.migrations.0049_incident_tracking`, `dashboard.read_model`,
`dashboard.workspace.catalog` e `dashboard.workspace.resources`.
**295/297 linhas, 99,33%**. Novos módulos e migração: **64/64, 100%**.
As duas linhas não executadas pertencem ao fluxo preexistente de anexos.
Mocks de ORM e testes SimpleTestCase sem banco; validação real dos campos,
tradução e preservação dos nomes originais, opções de intensidade, permissões,
serialização do histórico e proteção de exclusão.

Frontend:

```sh
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run test:coverage -- tests/incidents.test.ts tests/workspace.test.ts tests/dashboard.test.ts --coverage.include=app/components/ActivityIcon.vue --coverage.include=app/components/workspace/WorkspaceSidebar.vue
```

Executado em `frontend/`: **23 testes aprovados, 26/26 linhas (100%)** nos dois
componentes alterados. A primeira execução encontrou lacunas nos casos de navegação;
os testes foram complementados e a execução final passou.
`uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run typecheck`: passou.
Build passou em cópia isolada do frontend em `/tmp/babybuddy-incidents-preview/frontend`,
com o mesmo comando usando `npm run build`. Aviso preexistente de css.devSourcemap.

### Integration and regression checks

```sh
DATABASE_URL=sqlite:///:memory: uv run python manage.py test api_v2.tests.test_incidents_integration --settings=babybuddy.settings.test --noinput
uv run python manage.py makemigrations --check --dry-run --settings=babybuddy.settings.test
uv run python manage.py compilemessages -l pt_BR --settings=babybuddy.settings.test --ignore=.venv
```

3 testes de integração aprovados: catálogo inicial/repetição, CRUD via API,
persistência de intensidade, histórico por criança, proteção de FK, validação,
403 sem permissões e 401 sem sessão. Antes da inclusão de intensidade, passaram
38 testes combinados de integração/dashboard/workspace/rotas. A suite unitária e
os três testes de integração foram repetidos após a alteração final.
Nenhuma migração pendente; catálogo de tradução compilado.
Migração aplicada também ao banco descartável da prévia. Não executado PostgreSQL
nem upgrade de volume de produção; nenhuma mudança de contrato de container.
`git diff --check` global sinaliza CRLF em arquivos já modificados antes desta
feature; não normalizados para evitar alterações fora do escopo.

### Browser verification

Prévia isolada: frontend 3023, Django 8023, banco em `/tmp/babybuddy-incidents-preview`.
Conta e criança fictícias; nenhuma informação real da família alterada.
Não há tela clássica de intercorrências equivalente para migrar.

- Desktop, tema escuro, pt-BR: grupo de navegação e formulário com cinco situações;
  criança selecionada, data/hora, intensidade e notas; registro salvo com Febre/Moderada.
- Mobile 390×844, tema claro, pt-BR: edição, escolhas diretas quebrando em linhas,
  intensidade selecionada e ações Salvar/Cancelar fixas no rodapé.
- Mobile, tema escuro: detalhe com intensidade Intensa após edição e salvamento.
- Desktop: cadastro de Situação de teste, com confirmação na tela de detalhes.
- Desktop, inglês, claro: cinco opções traduzidas e situação personalizada preservada
  literalmente; formulário completo e intensidade Not specified/Mild/Moderate/Severe.
- Viewport temporário restaurado ao final. Nenhum token de tema compartilhado alterado;
  não se trata de auditoria de todas as telas ou de preferência do sistema.

## Completion

Concluído localmente. Migração não aplicada ao ambiente publicado, sem push ou deploy.
