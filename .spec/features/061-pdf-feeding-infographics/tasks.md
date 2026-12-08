# 061 — Tasks

- [x] Confirmar escopo PDF e inspecionar contratos/dados existentes.
- [x] Registrar método descritivo e limitação de tempo bilateral.
- [x] Implementar agregação, apresentação e traduções pt-BR com gettext.
- [x] Formatar também as comparações de mamadas sem minutos decimais, somente no PDF.
- [x] Retirar o gráfico de horários e a frase de faixa de seis horas após revisão estética solicitada pelo usuário.
- [x] Testar unidades >=95%, integração e regressões em Docker no Jatobá.
- [x] Gerar e inspecionar PDFs reais e sintéticos; registrar evidências.

## Environment and isolation

Host confirmado: jairo-Jatoba. Checkout fonte: c0f600c2, branch
feature/diaper-brand-weight-limits. Alterações concorrentes de fraldas preservadas.
Cópia exclusiva: `/home/jairomr/builds/babybuddy-pdf-feeding-061` montada em
`/workspace`; imagem de ferramentas existente `babybuddy-child-access-test:20261207`.
Comandos executados em `docker run --rm --network none`, com
`UV_PROJECT_ENVIRONMENT=/opt/venv uv run --frozen`. Nenhum container existente
foi modificado; nenhum serviço de preview foi exposto.

## Unit validation

```sh
uv run --frozen coverage run --rcfile=.coveragerc.pdf-feeding -m django test reports.tests.test_pdf_feeding_unit reports.tests.test_feeding_summary_unit reports.tests.test_pdf_unit reports.tests.test_growth_unit reports.tests.test_care_analysis_unit reports.tests.test_milestone_reports_unit reports.tests.test_care_infographics_unit --settings=babybuddy.settings.test --noinput
uv run --frozen coverage report --rcfile=.coveragerc.pdf-feeding
```

**62 testes aprovados, 538/538 linhas, 100% em cada um dos 10 módulos medidos.**
Escopo integral dos arquivos alterados de produção: feeding_breakdown,
feeding_summary_queries, care_analysis_queries, care_analysis_presentation,
care_infographics, pdf/duration, pdf/feeding, pdf/feeding_infographics,
pdf/queries e pdf/render. Domain retornou ao original e hourly foi removido;
nenhum código executável novo ficou fora da medição. Sem exclusões adicionais e sem integrar
cobertura de banco/E2E. Casos: limites/fuso, início fora do período, bilaterais,
empates, duração zero/ausente, quantidades inválidas/desconhecidas, porções sem
duplicação, unidades de perfil, permissões, formatação e escape. Regressão verifica
ausência do gráfico de horários e da frase de pico, mesmo quando existe um pico.

## Integration and formatting

```sh
uv run --frozen python manage.py test reports.tests.test_feeding_summary_integration reports.tests.test_pdf_integration reports.tests.test_care_analysis_integration --settings=babybuddy.settings.test --noinput
```

**11 testes aprovados**, SQLite descartável: snapshots, quantidades convertidas,
tempo bilateral, geração real, privacidade/download, CSRF/permissões e referências
OMS. Textos da API web/Android permanecem iguais; teste confere cálculos e posição
da comparação iguais no PDF, com formatação de duração diferente. Os logs de
PermissionDenied/disk full são cenários negativos deliberadamente simulados.

Primeira cópia omitiu reports/data devido ao filtro do rsync; arquivos oficiais de
referência foram copiados e a integração repetida com sucesso. Um teste comparava
textos completos de PDF e API; ajustado para verificar os mesmos números/posição
e a nova diferença de apresentação autorizada.

`uv run --frozen black --check`: aprovado nos arquivos mantidos; repetido nos dois arquivos da revisão final.
`uv run --frozen python manage.py compilemessages -l pt_BR --ignore=.venv --ignore=node_modules`:
aprovado; django.mo recompilado. `git -c core.whitespace=cr-at-eol diff --check`:
aprovado. Nenhuma mudança de modelo/migração faz parte desta feature.

## Authorized production-data copy

Usuário autorizou baixar dados da produção para testar no Jatobá nesta conversa.
Autenticação com acesso existente; somente GET de dados pela API v2 após conexão
da sessão. API DRF recusou a leitura com 403, sem tentativa de contornar permissão.
Baixados 285 detalhes: uma criança e 284 registros de cuidado/medidas, incluindo
119 alimentações. Exportação API, não backup integral do banco/arquivos/contas.
Importados pelos formulários em SQLite vazio dedicado em
`data/local-sandbox/babybuddy.sqlite3` na cópia exclusiva. Fontes e resultados em
`data/pdf-feeding-061/` e `output/pdf/pdf-feeding-061/`, fora do Git. Nenhuma foto,
anexo ou conta remota foi importada. Nenhum dado sintético foi inserido nessa cópia.

Gerados PDFs de 7/30/90 dias, término em 07/12/2026, fuso America/Sao_Paulo.
O relatório de 30 dias confere exatamente com a resposta de produção em count,
breast_count, breast_seconds, volume e weight. A cópia real não contém quantidade
de alimentação informada; os gráficos de volume/peso foram também exercitados em
snapshots sintéticos separados (fórmula 180 mL, leite materno 120 mL, comida 80 g).

## Visual inspection and artifacts

WeasyPrint no Docker; Poppler PNG para inspeção. Diretórios locais privados:
`output/pdf/pdf-feeding-061/` e `tmp/pdfs/pdf-feeding-061/`.

- PDF real de 30 dias: páginas inspecionadas após retirar o gráfico de horários,
  10 páginas, com alimentação e fralda examinadas ampliadas. Frase de seis horas removida.
- PDFs reais de 7 e 90 dias: renderizados e inspecionados, incluindo contagens por
  período, cartão de duração e ausência de volume informado.
- Exemplos sintéticos pt-BR/inglês: lados, tempo bilateral e tipos/unidades separados;
  páginas inspecionadas, sem cortes ou sobreposições. Fontes existentes preservadas.
- Cartão de duração ajustado de 15 para 14 pt para evitar unidade isolada na linha.
- Sem migração de workflow clássico/Nuxt, tokens de tema, APK ou teste físico Android.
- Revisão linguística dos novos textos feita em pt-BR e inglês; demais idiomas
  continuam usando o fallback gettext dos textos ainda não traduzidos.

Implementação e validação concluídas na cópia de teste. Sem commit, push, publicação
ou deploy de produção; downloads de PDFs previamente gerados não são modificados.

## Incident completeness correction

A pedido do usuário, corrigida a omissão de incidents/incident-types na cópia de
validação. A API v2 retornou seis situações e seis intercorrências; as seis
ocorrências foram importadas no SQLite exclusivo após backup
`data/local-sandbox/before-incidents.sqlite3`. Exportação adicional privada em
`data/pdf-feeding-061/production-incidents.json`. Produção permaneceu sem escritas.

O PDF agora mantém todas as intercorrências do período, incluindo data/hora,
situação, intensidade e notas completas. Não limita a cinco destaques; campo
não preenchido não recebe intensidade presumida. Tabela com cabeçalho repetível,
texto escapado e compatibilidade com snapshots antigos. Nenhum gráfico de
frequência foi acrescentado à seção.

Validação final no mesmo Docker/Jatobá:

```sh
uv run --frozen coverage run --rcfile=.coveragerc.pdf-feeding -m django test reports.tests.test_pdf_feeding_unit reports.tests.test_feeding_summary_unit reports.tests.test_pdf_unit reports.tests.test_growth_unit reports.tests.test_care_analysis_unit reports.tests.test_milestone_reports_unit reports.tests.test_care_infographics_unit reports.tests.test_pdf_incidents_unit --settings=babybuddy.settings.test --noinput
uv run --frozen coverage report --rcfile=.coveragerc.pdf-feeding
uv run --frozen python manage.py test reports.tests.test_pdf_incidents_integration reports.tests.test_pdf_integration --settings=babybuddy.settings.test --noinput
```

**65 testes unitários aprovados; 601/601 linhas, 100% em cada um dos 12 módulos.**
A medição passa a incluir pdf/domain (histórico completo) e pdf/incidents.
**4 integrações aprovadas** na revisão: filtro de criança/período, data/hora local,
sete ocorrências sem corte, intensidade não informada, permissão revogada, geração
real e privacidade de download. Integração separada da cobertura unitária.

PDFs de 7/30/90 dias regenerados com as seis ocorrências. PDF de 30 dias: 11 páginas,
seis linhas de intercorrências na página 10, conferidas ampliadas com dados reais;
paginação do documento inteiro inspecionada. Os totais de alimentação continuam
conferindo com a resposta original de produção. Nenhum deploy/push realizado.
