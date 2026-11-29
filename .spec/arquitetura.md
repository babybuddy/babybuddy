# Arquitetura atual

## Organização

A aplicação está organizada em um projeto Django com apps locais, persistência
via ORM, páginas renderizadas no servidor, a API existente em Django REST Framework
e a nova API em Django Ninja.

| Caminho | Responsabilidade |
| --- | --- |
| [babybuddy/](../babybuddy/) | Configuração, rotas principais, contas, preferências, middleware e interface compartilhada |
| [core/](../core/) | Modelos de domínio, formulários, atividades, medições e linha do tempo |
| [dashboard/](../dashboard/) | Painel de acompanhamento |
| [reports/](../reports/) | Relatórios e gráficos |
| [api/](../api/) | Rotas, serializers, autenticação e permissões da API |
| [api_v2/](../api_v2/) | Nova API Django Ninja, schemas e routers sob `/api/v2/` |
| [frontend/](../frontend/) | Dashboard Nuxt 4, Tailwind 4 e shadcn-vue; SPA local com proxy para Django |
| [webhooks/](../webhooks/) | Endpoints, eventos e entrega de notificações |
| [locale/](../locale/) | Traduções |
| [docs/](../docs/) | Documentação publicada com MkDocs |
| [static/](../static/) | Arquivos estáticos coletados para distribuição |

## Tecnologias declaradas

- Python e Django; o `Pipfile` declara `django = "~=5.0"`.
- Django REST Framework para a API existente; Django Ninja para novos endpoints.
- Templates Django, Bootstrap, jQuery e Sass na interface.
- Plotly para gráficos e Gulp para construção de assets e tarefas de desenvolvimento.
- O checkout ainda contém configuração Pipenv para dependências Python e npm
  para frontend. A convenção adotada é usar `uv`; a migração técnica do fluxo
  legado permanece pendente, conforme [AGENTS.md](../AGENTS.md).
- Gunicorn e WhiteNoise disponíveis na configuração de execução.

As versões são as declaradas neste checkout, não uma confirmação do ambiente
instalado. Fontes: [Pipfile](../Pipfile), [requirements.txt](../requirements.txt),
[package.json](../package.json) e [Gulp](../gulpfile.js).

## Persistência e configuração

Em [settings/base.py](../babybuddy/settings/base.py), o banco usa `DATABASE_URL`
quando fornecida; alternativamente usa as variáveis `DB_*`. Sem essas configurações,
o padrão é SQLite em `data/db.sqlite3`. As alterações de schema são versionadas
em migrations de cada app.

O cache padrão usa o banco de dados. Uploads usam o sistema de arquivos por padrão,
com configuração alternativa para armazenamento compatível com S3. Essas opções
não indicam qual infraestrutura está ativa nesta instalação.

Configurações de ambiente ficam em [babybuddy/settings/](../babybuddy/settings/).
Há também configurações do site em [site_settings.py](../babybuddy/site_settings.py)
e preferências por usuário em [models.py](../babybuddy/models.py).

O ambiente [sandbox](../babybuddy/settings/sandbox.py) fixa SQLite e mídia em
`data/local-sandbox/`, cache/email em memória e execução em loopback. A importação
[local_snapshot](../babybuddy/local_snapshot.py) restaura uma exportação da API
somente em base vazia, com validação de hashes e transação. O frontend usa a
projeção autorizada de [read_model](../dashboard/read_model.py) por handlers Ninja;
os formulários Django continuam responsáveis pelas alterações dos registros.

O [ambiente k3s de testes](../deploy/k3s/README.md) executa essa cópia no Jatobá:
Nuxt pré-compilado/Nginx e Gunicorn em um pod, PVC SQLite/mídia, uma réplica e
Recreate. Acesso por port-forward em loopback; nenhuma rota pública foi criada.
Configuração [k3s_test](../babybuddy/settings/k3s_test.py) mantém o isolamento,
desliga DEBUG e exige chave própria. Builds também são feitos no servidor.

## Dados centrais

`Child` é a referência dos registros de rotina e medições. `Timer` pertence a um
usuário e pode existir sem criança associada. `Tag` e `Tagged` organizam etiquetas.
`WeightPercentile` e `HeightPercentile` representam dados de percentis.

`AppData` guarda valores JSON identificados por criança, aplicação e chave. Esses
dados estão disponíveis pela API e administração, fora da linha do tempo de notas.
Consulte [core/models.py](../core/models.py) para campos, relações, constraints e
regras de exclusão; este resumo não substitui o schema.

## Contratos externos

- API existente sob `/api/`, registrada em [api/urls.py](../api/urls.py).
- API Ninja sob `/api/v2/`, composta em [api_v2/api.py](../api_v2/api.py), com
  namespace `api-v2`, documentação `/api/v2/docs` e schema `/api/v2/openapi.json`.
  O endpoint público `/api/v2/health/` retorna apenas `{"status": "ok"}`.
- Na API Ninja, autenticação por sessão é o padrão; autorização deve ser definida
  por feature. A autenticação por token da API existente não foi migrada.
- Na API existente, autenticação por sessão ou token e permissões por modelo estão configuradas em
  [settings/base.py](../babybuddy/settings/base.py) e [api/permissions.py](../api/permissions.py).
- Referências de contrato em [docs/api.md](../docs/api.md) e
  [openapi-schema.yml](../openapi-schema.yml).
- Webhooks enfileirados por sinais de criação, edição e exclusão. A entrega é
  executada pelo comando `deliver_webhooks`, separadamente das requisições web.
  Fonte: [sinais](../webhooks/signals.py) e [guia](../docs/configuration/webhooks.md).

Mudanças em modelos podem afetar simultaneamente formulários, API, importação,
gráficos e webhooks. Cada melhoria deve identificar quais desses caminhos alcança.


## Activity Timelines (007)

A API Ninja de períodos completos usa `dashboard.activity_charts` para projeção
autorizada das fontes existentes. O frontend separa o cálculo puro em
`lib/activityCharts.ts`, o acesso HTTP no composable e a apresentação em
`components/charts/`. Os quatro gráficos compartilham componentes, metadados,
tema e ícones. Essa composição orienta as próximas telas na migração para Nuxt.
Sem mudanças de schema ou de persistência. Ver
[Activity Timelines](features/007-activity-timelines/spec.md).
