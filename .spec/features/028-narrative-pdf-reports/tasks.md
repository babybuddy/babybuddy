# 028 — Tasks

- [x] Inspecionar arquitetura, requisitos e upstream.
- [x] Implementar domínio, renderizador, persistência e fila.
- [x] Implementar API, frontend e traduções.
- [x] Estender runtime distroless com Valkey e Celery.
- [x] Adicionar referências OMS para IMC, peso, altura e perímetro cefálico.
- [x] Testes unitários >=95% e integração separada.
- [x] Inspeção de PDFs e frontend no navegador.
- [x] Build, upgrade com volume existente e publicação preview.

## Unit verification — 2026-11-30

`uv run coverage run --rcfile=.coveragerc.pdf-reports -m django test reports.tests.test_growth_unit reports.tests.test_pdf_unit reports.tests.test_bmi_window_unit babybuddy.tests.test_container_runtime_unit babybuddy.tests.test_container_unit api_v2.tests.test_overview_summary_unit api_v2.tests.test_insights_unit api_v2.tests.test_event_history_unit --settings=babybuddy.settings.test`

65 testes aprovados, sem banco. `uv run coverage report --rcfile=.coveragerc.pdf-reports`:
**745/755 linhas (98,68%)**. Módulos novos, domínio de medidas, consultas, renderizador,
API e supervisor: 100%. Dez linhas não cobertas pertencem ao comportamento anterior
de feeding_occurrences em reports.insights (não alterado aqui). Não foram excluídas
para elevar a cobertura. Relatório em `evidence/python-unit-coverage.txt`.

`uv run npm --prefix frontend run test:coverage -- --coverage.include='app/components/workspace/PdfReports.vue' --coverage.include='app/components/workspace/ReportsWorkspace.vue' --coverage.include='app/components/workspace/EstimatedBmi.vue' --coverage.include='app/components/workspace/WorkspaceShell.vue' --coverage.reportsDirectory=coverage/pdf-reports`

Node 24 no PATH. **189 testes / 27 arquivos aprovados; 161/164 linhas (98,17%)**.
PdfReports e EstimatedBmi: 100%; ReportsWorkspace: 98,36%; WorkspaceShell: 96,82%.
`uv run npm --prefix frontend run typecheck`: aprovado.

## Integration and documents

`uv run manage.py test reports.tests.test_pdf_integration reports.tests.test_bmi_window_integration --settings=babybuddy.settings.test --noinput`: **4 testes aprovados**, SQLite descartável; geração real, PDF parseável, privacidade, CSRF,
permissões revogadas, despacho durável, dados OMS, cálculo por janela e ausência de
persistência de resultados derivados. Integração não contabilizada na cobertura unitária.

`uv run manage.py makemigrations --check --dry-run --settings=babybuddy.settings.test`:
nenhuma migração faltante. `uv run manage.py compilemessages --ignore=.venv --ignore=node_modules --ignore=frontend`: aprovado.
`uv run mkdocs build --site-dir /tmp/babybuddy-pdf-docs`: aprovado, avisos de páginas
preexistentes fora da navegação. Todos os 28 idiomas renderizados e texto extraído de
todas as páginas; amostras atuais em `output/pdf/`. Revisão visual em português,
inglês, japonês, coreano, chinês simplificado e hebraico; curvas finais inspecionadas
em português, japonês e hebraico. Não houve revisão linguística por falantes nativos.

## Browser verification

Interface Nuxt já existente, sem substituição de formulário clássico ou alteração
de tokens globais. Preservados registros/ações manuais existentes; adicionado painel.

- Relatórios: desktop claro e celular escuro, escolha de período/idioma, fila e download.
- Medidas: alternância IMC/peso/altura/perímetro cefálico; desktop escuro, celular claro
  e escuro, textos localizados, percentis e valores. Capturas com dados sintéticos
  em `evidence/`. A captura `who-mobile-light.png` é mobile, não desktop.
- Jatobá: título IMC, regra de cinco dias, valores corrigidos, geração de PDF de 30 dias
  pela interface até “Pronto para baixar”. Arquivo privado validado: quatro páginas,
  unidades corrigidas, IMC, explicação de cinco dias e curvas OMS.
- Nenhum APK gerado ou teste de dispositivo Android físico nesta feature.

## Runtime and upgrade

Upstream de referência: linuxserver/docker-babybuddy
`72538bc01647dee817890b378d1e56f2956f9afc`. Build em Jatobá com dependências do sistema
resolvidas por ldd no estágio de build; imagem final sem shell, apt, uv ou Node,
com Nginx, fontes Noto e libpq.

- Valkey interno + Celery reais: PDFs em pt-BR, en-US, he e ja, downloads autenticados.
- VALKEY_URL externo: quatro PDFs gerados, sem processo Valkey interno.
- CELERY_ENABLED=false: geração rejeitada; downloads existentes e Valkey disponíveis;
  nenhum worker/dispatcher Celery.
- Reinício: marcador AOF e PDFs preservados. Prioridade de URLs/override e retomada
  de tentativas abandonadas cobertas pelos testes unitários.
- Testes remotos sintéticos encerrados; containers/volumes mantidos para inspeção.
- Preview publicado em http://192.168.10.1:18767, imagem
  `babybuddy-custom-preview:20261130-pdf-reports`, ID
  `sha256:f88644856b61c75cdc54a883a6117953f6f422e67ab28d57cf587a0affef01ac`.
- Volume original preservado, backup SQLite íntegro antes do upgrade e comparação
  de **36 tabelas existentes** após atualização. Correção pontual de três pesos e
  uma altura explicitamente confirmada pelo usuário, com backup separado antes.
- Limite do preview aumentado de 768 MiB para 1 GiB para worker/renderização.
- Container anterior mantido parado para rollback. k3s e banco de produção não alterados.
- PostgreSQL permanece suportado pelo contrato existente, mas não executado nesta
  validação de runtime. Sem commit ou push.

## Concurrent change reconciliation

A feature 029 modificou reports.measurements/reports.bmi_estimates no mesmo workspace
para janela simétrica de ±5 dias durante esta implementação. Mudança preservada,
incluída nos testes e no build; explicação em tela/PDF ajustada nos 28 idiomas.
Nome visível apenas BMI/IMC. Nenhuma alteração nas regras da feature 029.
