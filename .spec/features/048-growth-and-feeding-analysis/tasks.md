# Tasks

- [x] Inspecionar contratos e confirmar site, Android, PDF e 15 mamadas anteriores.
- [x] Cálculos puros, consultas autorizadas e apresentação gettext compartilhada.
- [x] Integrar visão geral, relatórios de peso/altura/alimentação, Android e PDF.
- [x] Testes unitários, cobertura >=95%, integração e regressões.
- [x] Renderizar e inspecionar PDF em português: duas páginas, sem cortes ou
      sobreposição; ajustada paginação das novas seções e arredondamento.
- [x] Atualizar documentação web/PDF.
- [ ] Inspecionar web clássica e Nuxt em navegador, desktop/mobile claro/escuro.
      Inventário CUA retornou `apps: [], browsers: []`; comparação visual e
      inspeção das novas telas não foram possíveis. Fluxos/ações existentes
      não foram migrados; adição restrita aos textos analíticos.
- [ ] Validar fluxo Android conectado no aparelho. Sem navegador/dispositivo
      nesta sessão e `/dev/kvm` ausente no Jatobá. Testes de widgets não são
      evidência visual do fluxo real.

## Validation — 2026-12-04

Base web: feature/release-3.0.0, fcec8fdf4e8f18cd72d0ca671bee570207fa8776.
Sem alterações preexistentes no checkout web. Android: branch
feature/multiplatform-releases, fd4cc8fe1348d8ad083b96203a4342104b0bc72f;
alterações preexistentes de branding/versão/catálogos preservadas.

### Python unit tests

`uv run coverage run --rcfile=.coveragerc.care-analysis manage.py test
reports.tests.test_care_analysis_unit api_v2.tests.test_insights_unit
reports.tests.test_feeding_summary_unit reports.tests.test_pdf_unit
api_v2.tests.test_reports_unit api_v2.tests.test_report_figures_unit
api_v2.tests.test_activity_reports_unit api_v2.tests.test_medication_reports_unit
reports.tests.test_milestone_reports_unit --settings=babybuddy.settings.test
--noinput`: **66 aprovados**.

`uv run coverage report --rcfile=.coveragerc.care-analysis`: **98%** no escopo
explícito de 556 linhas; 545 cobertas. Os cinco módulos novos têm **100%**.
JSON `data/care-analysis-unit.json`; interseção do diff com linhas executáveis,
incluindo arquivos novos: **140/140, 100%**. Ausências do relatório global são
linhas preexistentes não alteradas. ORM/relógio mockados nas fronteiras;
sem testes de integração na medição.

### Integration and regressions

`uv run manage.py test reports.tests.test_care_analysis_integration
reports.tests.test_feeding_summary_integration reports.tests.test_pdf_integration
api_v2.tests.test_reports_integration --settings=babybuddy.settings.test
--noinput`: **12 aprovados**, banco SQLite descartável. Confirmados: igualdade
API/relatório/PDF, amostra de 15 excluindo atual, criança/data/permissões, datas
inválidas e sessão. `uv run manage.py check --settings=babybuddy.settings.test`:
sem problemas. Sem migrações.

### Frontend

`uv run npm exec --prefix frontend --package=node@24 -- node
frontend/node_modules/vitest/vitest.mjs run --root frontend --coverage
--coverage.include=app/components/workspace/CareInsights.vue
--coverage.include=app/components/workspace/CareInsightSections.vue
--coverage.include=app/components/workspace/FeedingSummary.vue
--coverage.include=app/components/workspace/ReportsWorkspace.vue
--coverage.include=app/components/workspace/CareOverview.vue`.

Escopo: componentes novos e todos os componentes Vue alterados, inclusive
código não executado; relatório em frontend/coverage/coverage-summary.json.
**234 testes aprovados, 39 arquivos**, sem erros não tratados.
Componentes novos: **100%**; agregado **99,24% (132/133 linhas)**.
Typecheck e build aprovados via `uv run npm exec --package=node@24 -- npm
--prefix frontend run typecheck` e `run build`.

### PDF and Android

`PYTHONPATH=. uv run python tmp/pdfs/care_analysis_preview.py`; renderização por
`pdftoppm -scale-to 1400 -png output/pdf/growth-feeding-analysis-preview.pdf
 tmp/pdfs/care-analysis`. Ambas as páginas finais foram inspecionadas.
Dados exclusivamente sintéticos. Arquivo: output/pdf/growth-feeding-analysis-preview.pdf.

Android em ../babybuddy-for-android/.spec/features/044-growth-and-feeding-analysis/:
12 testes direcionados, 230 da suíte completa aprovados (58 condicionais
ignorados), análise limpa, **51/51 linhas novas/alteradas cobertas**, APK debug
ARM64 compilado no Docker Jatobá. Diretório remoto exclusivo
~/builds/babybuddy-for-android/growth-feeding-20261204. Imagem Flutter 3.38.3
sha256:2bf694a4dc98069054e692cb97ca7b075c54974d026d6fb002629b8b06641173.

Sem commit, push, release ou implantação. API precisa ser implantada para o
APK consumir o novo endpoint. PDFs antigos preservam snapshots anteriores.
Status: implementação e validação automatizada entregues; inspeção web e
validação Android no fluxo conectado permanecem pendentes.

## Publication preparation — 2026-12-04

Usuário autorizou publicar servidor e APK no Jatobá. Versão 3.1.2; Android
3.1.2+34 (3.1.1+33 já distribuído anteriormente). API v2, banco e volumes
preservados; sem migrações ou mudanças no runtime/container.
Python alterado verificado com AST da versão 3.11; ajuste sintático da interpolação
no snapshot PDF para manter compatibilidade com a matriz configurada.
Documentação MkDocs strict aprovada. Publicação será conferida pelo workflow,
novo bundle público, rota protegida e download integral do APK com SHA256.
Estado anterior: buildId 37577529-7f20-4e45-ac5d-9ebe82a12ac3; endpoint
/api/v2/care-insights/ respondeu404 antes da publicação.

A suíte completa identificou uma única expectativa desatualizada no inventário
OpenAPI: test_routing exigia a lista exata de rotas sem care-insights. Inventário
atualizado com a rota aditiva; testes de roteamento repetidos e suíte completa
reiniciada antes de publicar a tag. Nenhuma rota legada alterada.
