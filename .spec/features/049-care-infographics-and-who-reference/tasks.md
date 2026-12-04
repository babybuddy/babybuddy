# Tasks

- [x] Inspecionar implementação e fontes oficiais OMS.
- [x] Implementar apresentação compartilhada e cards web/Android/PDF.
- [x] Testes unitários e cobertura >=95%, integração e regressões.
- [x] Renderizar PDF e verificar layouts disponíveis.
- [ ] Registrar resultados e limitações.

## Validation — 2026-12-04

Base backend9e4d7920, branch feature/release-3.0.0; Androidf075dc1,
feature/multiplatform-releases. Branding preexistente preservado.

Implementação: contrato aditivo metrics/comparison/details_label; paragraphs e
snapshots antigos preservados. Modelos WHO existentes consultados por idade/sexo.
Faixa P3–P97 inclusiva (não −2/+2 z). Ausência, idade corrigida, unidades g/in,
limites e projeções cobertos. Sem migração, alteração de permissão ou runtime.

- Unitários: `uv run coverage run --rcfile=.coveragerc.care-infographics manage.py
test reports.tests.test_care_infographics_unit reports.tests.test_care_analysis_unit
--settings=babybuddy.settings.test --noinput`; 14 testes. Relatório separado
  `data/care-infographics-unit.json`, todos os módulos novos/alterados de regras,
  consulta, apresentação e schema; render.py muda apenas string CSS, executada
  por test_pdf_snapshot_tracks_permissions_for_historical_analysis.
- Frontend: `uv run npm exec --prefix frontend --package=node@24 -- node
frontend/node_modules/vitest/vitest.mjs run --root frontend --coverage
--coverage.include=app/components/workspace/CareInsightSections.vue`:
  235 testes, 39 arquivos, 100% linhas10/10 e ramos13/13 do componente alterado.
  Typecheck e build aprovados por `uv run npm exec --package=node@24 -- npm
--prefix frontend run typecheck` e `run build`.
- Android: Docker Jatobá Flutter3.38.3, digest
  sha256:2bf694a4dc98069054e692cb97ca7b075c54974d026d6fb002629b8b06641173,
  diretório ~/builds/babybuddy-for-android/growth-feeding-20261204, 4CPUs/8GB.
  Análise limpa; 14 testes direcionados, cobertura161/161 (100%) do componente
  completo. Suíte232 aprovados,58 condicionais ignorados. Testes de widgets
  verificam320px/fonte1,6x, claro/escuro, expansão, referência ausente e fallback.
- PDF: `PYTHONPATH=. uv run python tmp/pdfs/care_infographics_preview.py`,
  `pdftoppm -scale-to 1200 -png output/pdf/care-infographics-preview.pdf
tmp/pdfs/care-infographics-final`. Três páginas renderizadas e inspecionadas,
  sem cortes/sobreposição. Exemplo sintético; fonte e cards preservados.
- Web visual: componente Vue real renderizado por Vite/SSR com fixture sintética
  em output/care-infographics, aberto via navegador CUA. Conferidos1280px e375px,
  claro/escuro, ícones, contraste, métricas e expansão nativa de detalhes.
  Imagens web-light.jpg, web-dark.jpg e web-mobile.jpg. Não é evidência de fluxo
  autenticado completo. Nenhum registro familiar alterado.
- Não há dispositivo Android conectado nesta sessão; fluxo autenticado no
  aparelho permanece pendente. Nenhum editor de registro foi migrado/alterado.

Publicação autorizada anteriormente pelo usuário; versão preparada3.1.3,
Android3.1.3+35. Build/download e implantação ainda pendentes de confirmação.

Gate unitário final: **198/198 linhas,100%**, seis módulos completos,14 testes.
Integração separada:8 testes aprovados (análises/PDF/alimentação), incluindo
uma única medida com referência OMS pela idade na data do registro.
`uv run npm exec -- gulp lint` e `uv run mkdocs build --strict`: aprovados.
Sintaxe dos fontes alterados conferida com AST Python3.11. Sem dependência nova.

## Release preparation

Suíte completa: `DATABASE_URL=sqlite:///:memory: uv run manage.py test
--settings=babybuddy.settings.test --noinput`: **1.085 testes, OK, 1 ignorado**,
191,782s. APK release universal 3.1.3+35 compilado em 128,7s no Docker Jatobá;
package org.babybuddy.preview.babybuddy_mobile, SDK mínimo29, certificado SHA256
6c51ef95bfb598e28ceec1eab2f1b7ee1e4541dd406ceaa7721a67130166a172,
igual ao APK 3.1.2. Artefato local/remoto SHA256
7d375c6ecc553b863d68de314700033fa28a6c4b4a4f8b74770081ad6010c0d3.

Revisão final de lint encontrou apenas formatação deste tasks.md, corrigida
antes do commit. Nenhum teste de execução falhou no gate final.
