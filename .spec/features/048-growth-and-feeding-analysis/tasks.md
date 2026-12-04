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

### Release validation and dispatch

Suíte completa final: `DATABASE_URL=sqlite:///:memory: uv run manage.py test
--settings=babybuddy.settings.test --noinput`: **1.079 testes, OK, um ignorado**,
171,354s. Roteamento: seis testes OK. Hook completo `uv run npm exec -- gulp lint`
aprovado. Commits servidor81f4e885 e299648e5; push da branch confirmado no
SHA299648e56c68e81a230f5e5310c3989a54c43522. Tag v3.1.2 enviada para esse commit;
workflow Container Release47345638003 iniciado. Implantação ainda em acompanhamento.

APK release universal3.1.2+34 gerado em154,8s no Docker Jatobá. Pacote
org.babybuddy.preview.babybuddy_mobile; SDKmínimo29; ARM64, ARMv7 e x86_64.
Mesmo certificado SHA2566c51ef95bfb598e28ceec1eab2f1b7ee1e4541dd406ceaa7721a67130166a172
verificado contra o APK3.1.1 servido anteriormente. Download versionado respondeu
HTTP200 e arquivo completo tem o mesmo SHA256 do build:
2ff81ff28f1450cd83181b6a844506239c939eeb9dc1c954fa8cd4a2abdc543a.
URL: http://192.168.10.1:18765/Baby-Buddy-3.1.2.apk.
Fonte móvel da feature publicada no commitc1f1c406997f6491396038aba6d23448f1b2f0b9.
Branding previamente aprovado/distribuído foi mantido no APK; alterações locais
preexistentes de branding continuam intactas, fora do commit desta feature.

### Publication verified

Workflow https://github.com/jairomr/babybuddy/actions/runs/47345638003:
image e deploy concluídos com sucesso em 04/12/2026. Site público respondeu 200
com buildId **1011b41b-0c29-4f15-8597-4f16f76e2ae9**. Health respondeu
`{"status":"ok"}`. Rota care-insights agora responde 401 sem sessão (antes 404),
preservando autenticação. OpenAPI público confirmou a rota e os campos insights
em FigureOutput e FeedingSummaryOutput. Bundle `/_nuxt/Cv7M_RbI.js` contém
`care-insights?child_id=`, confirmando o frontend novo servido.

Download versionado e alias http://192.168.10.1:18765/babybuddy.apk verificados
por leitura integral: ambos correspondem ao SHA256 do release validado acima.
APK anterior preservado como Baby-Buddy-3.1.1.apk. Nenhuma exposição de rede
alterada; download disponível na LAN do Jatobá. Evidências em output/release-3.1.2/.

Publicação concluída. Conferência visual no navegador e uso em aparelho real
continuam pendentes; verificações HTTP/bundle/build não substituem esses testes.
Nenhum registro da família foi criado ou alterado para validar a publicação.
