# 005 — Tarefas

- [x] Inspecionar o checkout, instruções e template solicitado.
- [x] Registrar escopo e plano técnico.
- [x] Implementar configurações locais e importação protegida.
- [x] Salvar snapshot atual da VM e restaurar em SQLite, conferindo dados/mídia.
- [x] Implementar API Ninja de sessão e dashboard com autorização.
- [x] Implementar frontend Nuxt/shadcn conectado ao backend local.
- [x] Testar Python e frontend, com 95% de cobertura unitária em cada escopo.
- [x] Executar integrações, regressões, typecheck e build.
- [x] Conferir interface em navegador, documentar comandos e resultado.

## Evidências

Verificações realizadas em 29/11/2026, com dependências Python via uv e Node 24
obtido por npm exec, sem alterar o Python/Node do sistema.

| Verificação | Resultado |
| --- | --- |
| Cópia da VM, somente GET | 88 registros: 1 criança, 49 alimentações, 16 trocas, 4 sonos, 3 pesos, 1 altura, 1 tummy time, 13 etiquetas; foto validada por SHA-256 |
| Conferência local | Valores serializados, relações, etiquetas, durações e datas equivalentes; `last_used` das etiquetas restaurado após vincular atividades |
| Unitários Python | 22 passaram; 100% de linhas, 239/239, em cada arquivo medido |
| API/integração + unitários | 31 testes passaram; após ajuste de datas de etiquetas, os 3 testes de integração foram executados novamente e passaram |
| Regressões Django | 578 testes passaram em 124,444 s; inclui os 7 testes unitários novos do importador |
| Unitários frontend | 16 passaram; 99,61% de linhas, 259/260; menor arquivo: CareDashboard.vue, 99,46%; demais arquivos executáveis: 100% |
| Frontend | typecheck e build Nuxt passaram; npm audit sem vulnerabilidades conhecidas no lockfile verificado |
| Sandbox Django | system checks sem problemas; arquivos CSS/JS clássicos servidos do diretório versionado |
| Catálogo pt-BR | msgfmt --check passou; advertências apenas de metadados preexistentes do cabeçalho |
| Formatação Python | Black --check passou nos 9 arquivos novos/alterados desta entrega |
| Documentação | 25 documentos e 150 referências locais validados; git diff --check passou |
| Navegador | Login, resumo, histórico (74 atividades), filtro/busca por anotação, medicação vazia, menu móvel e link local conferidos; layouts de 390 e 1440 px inspecionados |

Capturas locais: `data/local-sandbox/dashboard-desktop.jpg` e
`data/local-sandbox/dashboard-mobile.jpg`. Corrigidos durante a inspeção: largura
da tabela móvel, posicionamento do menu de registros, padding da busca e bordas.

## Escopo de cobertura

Python: `api_v2` sem testes, `babybuddy.urls`, `dashboard.read_model`,
`babybuddy.local_snapshot`, `babybuddy.settings.sandbox` e
`babybuddy.management.commands.restore_local_snapshot`. `.coveragerc.unit`
inclui arquivos não executados. Medição somente com SimpleTestCase, mocks das
fronteiras ORM/filesystem e cliente Ninja leve. Integração ORM/CSRF/transações
e a suíte legada foram executadas separadamente e não contam para a cobertura.

Frontend: todos os `.ts`/`.vue` em `frontend/app/` e `frontend/nuxt.config.ts`,
inclusive componentes shadcn incluídos no bundle. Vitest com Vue Test Utils,
mocks nas fronteiras fetch/composable e testes independentes dos componentes e
do composable real. CSS é validado pelo build e pela inspeção visual.
Relatórios locais: `data/local-sandbox/unit-coverage.json` e
`frontend/coverage/coverage-summary.json` (ignorados pelo Git).

## Comandos executados

Na raiz:

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit babybuddy.tests.test_local_snapshot_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage report --rcfile=.coveragerc.unit
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage json --rcfile=.coveragerc.unit -o data/local-sandbox/unit-coverage.json
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests babybuddy.tests.test_local_snapshot_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests.test_dashboard_integration --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py test api babybuddy core dashboard reports webhooks --exclude-tag=isolate --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py check --settings=babybuddy.settings.sandbox
uv run --no-project --with black black --check babybuddy/local_snapshot.py babybuddy/settings/sandbox.py babybuddy/management/commands/restore_local_snapshot.py babybuddy/tests/test_local_snapshot_unit.py dashboard/read_model.py api_v2/dashboard.py api_v2/tests/test_dashboard_unit.py api_v2/tests/test_dashboard_integration.py api_v2/tests/test_routing.py
msgfmt --check -o locale/pt_BR/LC_MESSAGES/django.mo locale/pt_BR/LC_MESSAGES/django.po
git diff --check
```

Dentro de `frontend/`:

```bash
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run test:coverage
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run typecheck
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run build
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm audit --json
```

## Dados e limitações

Snapshot bruto, mídia, conferência e backups ficam em
`data/local-sandbox/exports/20261129T170839Z/`, com acesso local restrito.
O backup `verified-local.sqlite3` preserva a base após conferência de timestamps.
O importador recusa sobrescrever dados existentes e qualquer outro destino.
Nenhuma escrita na VM, conta remota importada ou publicação foi realizada.

Implementado o dashboard local; edição ainda usa formulários clássicos locais.
O limite de 500 registros por categoria gera aviso de projeção incompleta na UI.
As features 002/003/004 continuam planejadas. A migração integral do tooling para
pyproject/uv.lock e o bloqueio de cobertura no CI permanecem pendentes.
