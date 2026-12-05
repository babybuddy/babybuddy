# Tasks

- [x] Inspecionar implementação e fontes oficiais OMS.
- [x] Implementar apresentação compartilhada e cards web/Android/PDF.
- [x] Testes unitários e cobertura >=95%, integração e regressões.
- [x] Renderizar PDF e verificar layouts disponíveis.
- [x] Registrar resultados e limitações.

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

## Publication dispatched

Commit servidor 6f027a342839b37059b0ad11a4abab1b933c383f enviado com a tag v3.1.3.
Workflow Container Release 47352621673 em andamento. Android commit 4920c51
publicado na branch feature/multiplatform-releases, sem incluir branding alheio.
Download http://192.168.10.1:18765/Baby-Buddy-3.1.3.apk conferido por leitura
integral e SHA256 idêntico ao build. Alias babybuddy.apk ainda preservado na
versão anterior até confirmação da implantação do servidor.

## Weekly comparison and scientific-method update

Durante a publicação o usuário escolheu 7 dias anteriores, mediana/faixa central,
solicitou excluir pontos fora da curva e registrar exigência científica nos dois
AGENTS.md. Implementada janela de 168h, quartis tipo7 e fences1,5×IQR. Registros
preservados, última mamada sempre avaliada, contagens explícitas. Fonte NIST na
interface; especificação distingue método estatístico, escolha de produto e OMS.

- 15 unitários, **255/255 linhas (100%)**, sete módulos completos, mesmo comando
  coverage documentado acima com care_analysis_presentation incluído no escopo.
- 9 integrações aprovadas; limite de exatamente7 dias incluído, anterior a ele
  excluído, duas durações extremas desconsideradas e contagem de registros intacta.
- Frontend:5 testes direcionados aprovados após o novo contrato semanal;100%
  linhas/ramos do componente. A suíte235 passou antes desta extensão; fontes
  Vue não mudaram nesta etapa, somente dados do servidor e teste do contrato.
- Android:análise e14 testes direcionados repetidos no Docker Jatobá, incluindo
  faixa semanal, mediana, exclusões e fonte NIST em320px/fonte1,6x.
- PDF:prévia regenerada com duas exclusões. Ajustada compactação dos cards sem
  reduzir fonte; três páginas, todas inspecionadas. Screenshot
  output/care-infographics/weekly-web-light.jpg; navegador conferiu nova amostra
  e detalhes em1280px claro e375px escuro. Apenas prévia sintética do componente.
- AGENTS.md exige fonte/metodologia OMS aplicável, evidência científica,
  documentação de fórmulas/limites e distinção explícita de estatística pessoal.

A publicação3.1.3 concluiu image/deploy, build público
c469615c-e167-4e04-aef5-41737cbb4e36. A alteração semanal prepara3.1.4/Android+36;
alias continua3.1.2 até concluir a nova implantação. Não foi movida tag existente.

Validação final semanal: análise Android limpa,14 testes,161/161 linhas do
componente cobertas. APK3.1.4+36 gerado em93,3s. Nova execução da suíte completa
foi interrompida com SIGTERM (exit143), sem resultado final nem falha de asserção;
reiniciada em weekly-backend-tests-retry.log. Não contabilizar execução interrompida
como aprovação. Lint e documentação strict aprovados após a atualização.

Segunda execução integral também recebeu SIGTERM sem falha de asserção. A suíte
foi dividida por apps: `uv run manage.py test reports api_v2` (337 testes, OK,
22,435s) e `uv run manage.py test babybuddy` (123 testes, OK,58,481s), com
DATABASE_URL=sqlite:///:memory: e --settings=babybuddy.settings.test --noinput.
Grupo core/dashboard/api em andamento. Os gates unitários/integração da feature
estão aprovados. Não foi atribuída uma causa não comprovada ao sinal recebido.

APK final3.1.4+36 e download versionado conferidos:
SHA2566b367a09163fdc3fc5132d5bffc51b0f229b134c7b1cbb73113118961204a5b0.
Certificado preservado. Android commit6f965a6 enviado; fonte do componente continua
compartilhando somente apresentação, cálculos permanecem no servidor.
Alterações concorrentes da feature050 e seu índice preservadas fora deste commit.

Validação isolada final aprovada: árvore Git
cbe7c3b9c6babe91ed92e8bf77ebfff82d548f9a, sem alterações concorrentes da feature050.
`uv run npm exec -- gulp lint`: aprovado. `DATABASE_URL=sqlite:///:memory:
uv run manage.py test --settings=babybuddy.settings.test --noinput`:1087 testes
em170,230s, OK (1 ignorado). Logs em output/care-infographics/isolated-{lint,tests}.log.
As falhas do grupo restante no checkout compartilhado envolveram somente código
concorrente da feature050; a árvore isolada foi validada integralmente.
Commit preparado a partir da árvore validada para preservar os arquivos e o índice
concorrentes; esta anotação é a única diferença documental posterior à validação.

Final release3.1.4: workflow47356150125 image/deploy succeeded. Site HTTP200,
new build0574e73c-7e61-4150-9060-27e0c84cad15 verified. Versioned APK and
babybuddy.apk alias on Jatobá verified by complete download, SHA256
6b367a09163fdc3fc5132d5bffc51b0f229b134c7b1cbb73113118961204a5b0.
Documentation strict build passed. Physical Android device and authenticated
family flow were not available; synthetic browser/PDF and widget checks recorded above.
