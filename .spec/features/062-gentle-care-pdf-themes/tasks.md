# 062 — Tasks

- [x] Ler especificações, contratos PDF, catálogo e modelos de cuidados.
- [x] Revisar cópia real e consultar dados adicionais de produção com acesso autorizado.
- [x] Inspecionar visualmente o PDF anterior e identificar repetição de gráficos.
- [x] Registrar direção infantil, infográficos com propósito e preservação do tema atual.
- [x] Montar duas propostas HTML/SVG com dados reais e conferir contagens por assertions.
- [x] Renderizar em Docker no Jatobá; corrigir quebras de página da primeira versão.
- [x] Inspecionar a última renderização completa e registrar arquivos entregues.
- [x] Implementar seletor, persistência, migração e integração de temas na API/Nuxt.
- [x] Localização com gettext/pt/pt_BR, testes unitários >=95% e integração.
- [x] Validar períodos até 365 dias, permissões, casos vazios e janela independente de sono.
- [x] Implementar relógio de 24 horas, sol/lua e médias por horário inicial dia/noite.
- [ ] Inspeção manual do seletor no navegador e PDFs em idiomas extensos.

## Initial proposal evidence (historical)

Host confirmado `jairo-Jatoba`; imagem `babybuddy-child-access-test:20261207`.
Diretório exclusivo `/home/jairomr/builds/babybuddy-pdf-feeding-061`, sem alteração
de containers existentes. Renderização com `docker run --rm --network none`,
`UV_PROJECT_ENVIRONMENT=/opt/venv`, `uv run --frozen python` e WeasyPrint.

Artefatos em `output/pdf/gentle-care/`; gerador temporário em
`tmp/pdfs/gentle-care/build.mjs`. Ambos ignorados. Dados pessoais não incluídos
nos arquivos da especificação. Assertions conferem 119 mamadas, 69 trocas,
6 intercorrências, 49 doses dadas, 3 não dadas e 2 conquistas.

Não houve alteração de código de produção naquela etapa de propostas. Validação
de documentos substitui cobertura artificial; cobertura da futura implementação
permanece pendente. Nenhuma publicação ou escolha de tema no app foi feita.

## Initial artifact verification (historical)

Ambas as versões têm seis páginas A4. PNGs finais inspecionados: azul páginas
1–6 e contato rosa com páginas 1–6; sem sobreposição de rodapés após ajustes.
`pdftotext -layout` e `cmp` confirmaram texto idêntico entre temas. Assertions
confirmaram seis páginas e a presença das contagens e detalhes esperados.
Arquivos entregues: `output/pdf/gentle-care/child-care-blue.pdf` e
`output/pdf/gentle-care/child-care-pink.pdf`. O tema atual não foi alterado.

## WHO restoration revision (historical)

Comparações restauradas nos dois temas: 5 pesos, 2 alturas, 1 perímetro cefálico
e 6 IMCs calculados, cada painel com 5 curvas OMS preservadas do snapshot.
Assertions verificaram nomes/comprimentos das séries, valores finitos, referência
na data de cada última medida e oito páginas. `cmp` confirmou texto equivalente
entre temas. Páginas 7 e 8 dos dois PDFs inspecionadas em PNG a 1300 pixels, sem
cortes ou sobreposição; páginas anteriores preservadas, salvo numeração e remissão
na página 3. Versão atual substitui os artefatos anteriores de seis páginas.

## Implemented API, themes and sleep clock — 2026-12-07

Contrato Ninja existente estendido com `theme=current|blue|pink`, default atual,
período inteiro de 1–365 dias e opções/limite na listagem. Migração preserva
snapshots e arquivos anteriores. Nuxt oferece temas e 7/30/90/180/365 dias.
Permissões continuam verificadas na solicitação, geração e download.

Sono: janela inclusiva de 90 dias, independente do período principal; agrupamento
por início local, dia 06–18h e noite 18–06h; médias circulares, duração real média,
contagem/amostra, exclusões visíveis e ausência de média com dados insuficientes.
Sol e lua dividem a face do relógio; arcos e rótulos distinguem os dois grupos.
Curvas OMS e referência por perfil preservadas. Incidentes completos e doses com
confirmações reutilizam os dados autorizados, sem inferir cuidado em dias vazios.

### Automated validation

Todos os comandos de projeto abaixo executados em Docker no host confirmado
`jairo-Jatoba`, checkout exclusivo acima. Imagens Python
`babybuddy-child-access-test:20261207` e Node
`babybuddy-child-access-node:20261207`; sem alterar containers de aplicação.

```sh
uv run --frozen coverage run --rcfile=.coveragerc.pdf-themes -m django test reports.tests.test_pdf_themes_unit reports.tests.test_pdf_unit reports.tests.test_growth_unit reports.tests.test_pdf_feeding_unit reports.tests.test_feeding_summary_unit reports.tests.test_care_analysis_unit reports.tests.test_milestone_reports_unit reports.tests.test_care_infographics_unit --settings=babybuddy.settings.test --noinput
uv run --frozen coverage report --rcfile=.coveragerc.pdf-themes
uv run --frozen python manage.py test reports.tests.test_pdf_themes_integration reports.tests.test_pdf_integration reports.tests.test_pdf_incidents_integration reports.tests.test_feeding_summary_integration reports.tests.test_care_analysis_integration --settings=babybuddy.settings.test --noinput
uv run --frozen npm --prefix frontend run test:coverage -- tests/pdfReports.test.ts --coverage.include=app/components/workspace/PdfReports.vue
uv run --frozen npm --prefix frontend run typecheck
uv run --frozen npm --prefix frontend run build
uv run --frozen python manage.py makemigrations reports --check --dry-run --settings=babybuddy.settings.test
uv run --frozen python manage.py compilemessages -l pt_BR -l pt --ignore=.venv --ignore=node_modules
```

- 71 testes unitários Python passaram. Escopo de 13 módulos explicitamente
  incluídos em `.coveragerc.pdf-themes`: 577/578 linhas, **99,83%**; renderizador
  107/108, **99,07%**; cada outro módulo **100%**. Integração não entra nessa medição.
- 15 testes de integração passaram, incluindo migração com relatório existente,
  restrições, geração/download real, ano e preservação de 35 intercorrências.
- 6 testes do componente passaram: **100% linhas**, **96,29% branches**.
- Typecheck, build Nuxt, compilação dos catálogos e verificação de migrações passaram.
- Formatação Black e `git diff --check` dos arquivos da feature passaram.

### Rendered artifacts and inspection

O renderizador real gerou `api-{current,blue,pink}-{7,365}days.pdf` em
`output/pdf/gentle-care/`, com cópia autorizada e complementos salvos. Gerador
temporário: `tmp/pdfs/gentle-care/render_api_preview.py`. Dados/artefatos ignorados
no Git; período anual não inventa histórico que a criança ainda não possui.

Inspecionadas todas as 11 páginas dos temas azul e rosa de 365 dias e todas as
10 páginas do azul de 7 dias, via PNG/Poppler. Relógio mostra a mesma janela e
médias nas duas durações. Ajustados preenchimento das fraldas, quebra da tabela
de intercorrências, separação de data/horário e tradução de confirmação de dose.
Texto extraído por `pdftotext -layout` é idêntico entre azul e rosa anuais (`cmp`).
PDFs anuais finais: `api-blue-365days.pdf` e `api-pink-365days.pdf`.

Não houve publicação, push ou alteração de produção. Inspeção do seletor no
navegador indisponível nesta sessão (`cua.getState`: nenhum navegador). Não se
reivindica validação visual manual do frontend nem execução em PostgreSQL;
as migrações e restrições foram testadas no banco SQLite isolado.

## Release 3.7.0 validation — 2026-12-07

Publicação solicitada pelo usuário. Checkout isolado baseado em origin/master
`a9c83fc3`, preservando a feature 060 já integrada. Docker Jatobá em
`/home/jairomr/builds/babybuddy-pdf-theme-release`, imagens já documentadas acima.
Reexecutados: 71 testes unitários (577/578 linhas, 99,83%), suíte `reports`
com 139 testes aprovados, 6 testes Vue (100% linhas), typecheck, build Nuxt,
`uv sync --frozen` e verificação de migrações sem alterações pendentes.
Versão 3.7.0 em pyproject.toml e uv.lock. Publicação e verificação online em andamento.

Lint completo (`uv run --frozen npm exec -- gulp lint`) aprovado no Docker
Jatobá após formatação djlint/Prettier. Três testes de integração dos temas
reexecutados e aprovados após formatar o template. Hook local sem node_modules;
a mesma verificação foi executada no ambiente Docker antes do commit.

Publicação confirmada em 2026-12-07: tag v3.7.0 no commit c69e2467,
workflow Container Release 47948823837 com imagem e deploy aprovados.
Consulta autenticada de produção confirmou os rótulos Tema atual, Caderninho azul
e Caderninho rosa; períodos 7/30/90/180/365 e máximo de 365 dias. OpenAPI também
confirma o parâmetro theme. Sem criação de relatórios ou alteração de registros
familiares na verificação. APK 3.7.1+54 já publicado na API (AppRelease 14).
Ajuste somente de formatação de dois testes para Python 3.14 publicado em master
no commit 3bc71525; 12 testes correspondentes passaram no Jatobá.
Matriz CI 47949136459: testes completos e lint aprovados em Python 3.11, 3.12,
3.13 e 3.14. Validação física no Android continua não realizada.
