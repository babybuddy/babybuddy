# 024 — Tasks

- [x] Inspecionar modelos e especificações 021/022/023.
- [x] Implementar três relatórios com permissões por app/modelo.
- [x] Reutilizar períodos, séries, tabela, exportação, ícones e temas.
- [x] Testar regras, integração, frontend e localização.
- [x] Inspecionar interface com dados sintéticos.
- [x] Publicar na porta 18767 preservando maria-config, usuários e senha.

## Validation — 2026-11-30

Backend: 42 testes unitários aprovados; 158/158 linhas (100%), combinado com branches
99%. Escopo completo de reports.activity_events, reports.catalog, reports.services,
api_v2.reports e dashboard.workspace.i18n. Mocks nos limites ORM/conta; regras reais.

```sh
uv run coverage run --rcfile=.coveragerc.custom-activities --data-file=data/.coverage.activity-reports --source=reports.activity_events,reports.catalog,reports.services,api_v2.reports,dashboard.workspace.i18n -m django test api_v2.tests.test_reports_unit api_v2.tests.test_activity_reports_unit api_v2.tests.test_child_reference_unit api_v2.tests.test_insights_unit api_v2.tests.test_measurement_units_unit api_v2.tests.test_medication_reports_unit api_v2.tests.test_event_history_unit --settings=babybuddy.settings.test
uv run coverage report --rcfile=.coveragerc.custom-activities --data-file=data/.coverage.activity-reports
```

Integração separada: 6 testes aprovados, banco SQLite descartável:

```sh
DATABASE_URL=sqlite:///:memory: uv run python manage.py test api_v2.tests.test_reports_integration api_v2.tests.test_activity_reports_integration --settings=babybuddy.settings.test --noinput
```

Frontend: 156 testes aprovados, 190/190 linhas (100%) no escopo modificado, branches
98,24%. Node 24.22.3 no PATH. Typecheck aprovado. Build Nuxt aprovado em Docker/Jatobá.

```sh
uv run npm --prefix frontend run test:coverage -- --coverage.include='app/lib/reports.ts' --coverage.include='app/lib/reportData.ts' --coverage.include='app/components/charts/DataSeriesReport.vue' --coverage.reportsDirectory=coverage/activity-reports
uv run npm --prefix frontend run typecheck
```

Black e diff whitespace dos arquivos alterados passaram. Cobertura unitária não
inclui integração nem representa cobertura de todo o repositório.

## Visual inspection

Prévia local isolada com dados sintéticos. Desktop escuro: intercorrências por
situação, quantidade e duração de atividades; identificação da série única, tabela
com contagem 2 e duração em minutos. Mobile 390×844 claro: duração, seleção de
período e tabela. Corrigido rótulo de tópico sem tradução; atualização da cópia local
do ícone confirmou ClipboardPlus para intercorrências. Nenhum token global alterado.
Viewport restaurado. Não há tela clássica equivalente a estes novos relatórios;
os controles existentes de relatórios foram reutilizados. Não foi realizada auditoria
visual de toda a aplicação nem teste visual em inglês.

Evidência: [activity-count-dark.jpg](evidence/activity-count-dark.jpg).
Captura mobile fullPage falhou por timeout; o viewport móvel foi inspecionado pelo
screenshot normal, sem alegar artefato móvel salvo.

## Deployment

Imagem local Jatobá `babybuddy-custom-preview:20261130-activity-reports`;
container `babybuddy-custom-preview`, mesma porta LAN 18767 e volume `maria-config`.
Backup SQLite online em `/config/data/before-activity-reports.sqlite3`, integrity ok.
Container anterior preservado parado como `babybuddy-custom-preview-before-reports`.
Build remoto: `~/builds/babybuddy-custom-preview-20261130/build-activity-reports.log`.

HTTP real com sessão/CSRF: login existente, frontend e os três endpoints novos 200.
Base atual sem registros destes tipos: respostas vazias corretas; nenhum dado
sintético inserido na base da criança. Conteúdo das tabelas de cuidados/atividades e
usuários comparado com backup; apenas last_login excluído por ser atualizado pelo
login de verificação. Dados e senha preservados. Não houve migração nova.
