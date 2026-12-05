# 021 — Tasks

References: [specification](spec.md) and [technical plan](plan.md).

## Delivery

- [x] Redesenhar as 20 entradas atuais por tipo de dado, mantendo aliases antigos.
- [x] Intervalos em barras com pares de horários, totais por série, curvas SVG e faixas diárias.
- [x] Integrar medicamentos aos tratamentos e confirmações existentes, com registros avulsos separados.
- [x] Sexo no perfil e referência OMS automática; opção de desligar preservada.
- [x] Exportação CSV completa, seleção acessível, localização e unidades explícitas.
- [x] Atualizar SQLite local com backup, GET remoto e merge sem exclusão.
- [x] Documentação e validação local; sem publicação/deploy.

## Unit validation — 2026-11-30

- `uv run coverage run --rcfile=.coveragerc.insights manage.py test --pattern='test*unit.py' --settings=babybuddy.settings.test --noinput`: 191 testes aprovados.
- `uv run coverage report --rcfile=.coveragerc.insights`: 480/480 linhas, **100%**.
  Escopo inclui serviços de relatórios, referências, medidas, adaptadores de eventos e
  medicamentos, endpoint Ninja, unidades/conversão e merge do snapshot. ORM, rede,
  arquivos e outras dependências são simulados nas unidades pertinentes.
- Linhas adicionadas dos arquivos compartilhados medidos separadamente pelo diff:
  192/192, **100%**, incluindo Child/model/form. Código histórico inteiro não foi
  usado como denominador da feature. Exportar o JSON do escopo histórico completo
  reportou 67% e acionou o limite global; isso é diagnóstico, não a cobertura da mudança.
- `uv run npm --prefix frontend run test:coverage`: 132 testes / 20 arquivos aprovados.
  Nos oito módulos de apresentação/adaptação desta feature: 266/267 linhas, **99,63%**.
  ReportsWorkspace: 60/61 (98,36%); DataSeriesReport, MedicationReport, PatternReport,
  ValueBars, medicationReports, reportData e reportExport: 100% cada.
- Requisições, download, relógio e dependências são simulados quando pertinentes.
  Casos incluem vazios, unidades, permissões, grupos de tratamento, intervalos,
  mudança de dia/fuso, CSV e interação com os componentes reais.

## Integration and build — separate evidence

- `uv run manage.py test api_v2.tests.test_medication_reports_integration api_v2.tests.test_child_reference_integration api_v2.tests.test_reports_integration api_v2.tests.test_workspace_integration careplans.tests.test_integration core.tests.tests_forms api.tests --settings=babybuddy.settings.test --noinput`: **283 testes aprovados**.
- `uv run npm --prefix frontend run typecheck`: aprovado.
- Build isolado em `/tmp/babybuddy-insights-build`, via `uv run npm run build`:
  aprovado; cliente principal 393,50 kB (123,66 kB gzip), sem carregar Plotly no workspace.
- `uv run manage.py makemigrations core --check --dry-run --settings=babybuddy.settings.test`:
  nenhuma mudança pendente em core.

## Browser verification

Baseline: gráfico clássico fornecido pelo usuário e comparação anterior da feature 017.
Não houve uma nova inspeção completa de todos os formulários clássicos nesta feature.

- Desktop escuro: visitadas as 20 entradas do catálogo, incluindo estados vazios.
- Desktop claro e celular 390×844 claro/escuro: peso, intervalos de alimentação,
  horários de alimentação, doses administradas e intervalos por medicamento.
- Inspecionados valores/unidades, contraste, distribuição responsiva, curvas de meninas
  e detalhes de doses; confirmado estado vazio de intervalos com apenas uma dose.
- Expansão de data no gráfico de horários apresenta botões legíveis para as ocorrências.
- Perfil local conferido com menina selecionada. Preferência de tema restaurada a Sistema.
- Capturas: `data/new-reports-preview/`. São evidências locais privadas, não versionadas.
- A revisão cobre os relatórios citados; não equivale à revisão de todas as telas do app.

## Local snapshot

- Leitura da API em 2026-11-30; 109 registros exportados, 21 criados no merge.
- Backup SQLite: `data/local-sandbox/before-api-refresh-20261130-143619.sqlite3`.
- Snapshot: `data/local-sandbox/exports/api-refresh-20261130-143532/snapshot.json`.
- Conversão explícita posterior: 3 pesos kg e 1 altura cm classificados; backup de
  medidas no mesmo diretório. Nenhuma escrita remota ou exclusão local.
- Cinco medicamentos da API são registros avulsos; planos não expostos pela origem.
  O vínculo de confirmações a tratamentos foi validado nos testes isolados e de integração.
- Chave temporária removida; credenciais não registradas nesta documentação.
