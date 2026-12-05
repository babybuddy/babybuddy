# 017 — Tasks

- [x] Inspecionar código e interface clássica; registrar autorização para redesenho.
- [x] Implementar catálogo/API Ninja, componentes, navegação e tradução.
- [x] Manter contratos clássicos, curvas OMS e consultas completas por criança.
- [x] Corrigir intervalos de alimentação e divisão de sono por dia/fuso.
- [x] Testar unidades, permissões, falhas, exemplos e compatibilidade.
- [x] Verificar layout, cores, teclado, tabela e exportação no navegador.
- [x] Atualizar documentação, índice e referência da feature 009.

## Browser evidence — 2026-11-30

Referência clássica em localhost:8001: catálogo com 23 relatórios e gráfico de
duração média de alimentação. Inspecionados os períodos, legenda, dois eixos,
zoom, exportação e apresentação antiga. O usuário autorizou explicitamente
modernizar estrutura/interações sem seguir o mesmo sistema.

Prévia Nuxt em localhost:3001, API em localhost:8002. Banco temporário separado,
criado por backup SQLite da cópia local; exemplos sintéticos em outra criança
(`Report Examples`). Nenhuma escrita nos bancos/volumes existentes.

Foram abertos os 23 relatórios em desktop e 390×844, nos temas claro e escuro;
confirmados gráfico presente e ausência de alertas de erro. Capturas de cada
variante estão em `data/reports-preview/` (artefatos locais ignorados pelo Git).
Inspeção visual detalhada: alimentação média, totais/padrão de sono e curvas OMS,
em desktop e mobile; correções aplicadas ao contraste escuro e diferenciação das
curvas. A revisão das capturas não constitui auditoria automática de contraste.

- Catálogo, agrupamento, seleção de criança, ausência de seleção e carregamento.
- Erro real de carregamento durante reinício e recuperação pelo botão Retry.
- Tema do sistema inicialmente escuro, mudança claro/escuro e preferência
  persistida após recarregar. Os tokens novos são exclusivos dos relatórios.
- Curvas OMS: medição contínua destacada e referências pontilhadas; controles
  com indicador de cor e rótulo, inclusive ação por tecla Space em P97.
- Tabela: datas e decimais em pt-BR, dados completos, rolagem independente.
- Exportação PNG testada no navegador e imagem inspecionada: título, eixos,
  curvas e legenda presentes. Exportar não altera o gráfico exibido.
- Estados sem dados e sem permissão também cobertos por testes determinísticos;
  estados sem seleção inspecionados no navegador.

## Unit coverage

### Backend

Comando: `uv run coverage run --rcfile=.coveragerc.reports manage.py test api_v2.tests.test_reports_unit api_v2.tests.test_report_figures_unit --settings=babybuddy.settings.test`.

- 9 testes passaram, com subcasos para os 23 relatórios e os 19 geradores.
- ORM, gráficos (nos testes dos serviços) e renderização HTML são substituídos
  nos limites; geradores são exercitados realmente com queries em memória.
- `uv run coverage report --rcfile=.coveragerc.reports`: **69/69 linhas, 100%**
  em `api_v2/reports.py`, `reports/catalog.py` e `reports/services.py`.
- Os geradores completos são coletados na mesma execução. Exportação:
  `uv run coverage json --rcfile=.coveragerc.reports --include='reports/*,api_v2/reports.py' -o data/reports-unit-coverage.json --fail-under=0`.
- A interseção das linhas adicionadas/alteradas de `git diff --unified=0 -- reports/graphs`
  com statements executáveis do JSON foi conferida por
  `uv run /tmp/report_diff_coverage.py`: **66/66 linhas alteradas, 100%**.
  A cobertura do código legado não alterado não foi usada para diluir essa medida.
- `.coveragerc.unit` também foi estendida para o catálogo e serviço novos.
- Regressão unitária geral: `uv run coverage run --rcfile=.coveragerc.unit manage.py test --pattern='test*unit.py' --settings=babybuddy.settings.test --noinput`, seguida de report: **136 testes passaram**, **1847/1848 linhas** no escopo configurado. Posteriormente foi acrescentado o caso unitário do horário repetido no fim do DST, aprovado na suíte específica acima.

### Frontend

Comando: `uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run test:coverage --prefix frontend`.

Resultado final: **104 testes passaram em 13 arquivos**.

A suíte inclui dependências gráficas/observadores simulados, componentes Vue reais,
permissões da navegação, seleção, erros/retry, temas, períodos, datas, tabela,
exportação, desmontagem e configuração do backend de desenvolvimento.

Escopo de produção novo: `ReportChart.vue`, `ReportsWorkspace.vue` e `lib/reports.ts`.
Medição final: respectivamente **98,71%**, **100%** e **100%** de linhas
(204/205 linhas combinadas, **99,51%**). Os arquivos de navegação alterados
`WorkspaceShell.vue` e `WorkspaceSidebar.vue` ficaram em **96,66%** e **95,65%**.
O `.d.ts` contém somente declarações, sem comportamento executável.

O relatório geral não substitui o escopo acima. Typecheck e build Nuxt passaram.

## Integration and regression

`uv run manage.py test reports.tests api_v2.tests.test_reports_integration api_v2.tests.test_routing --settings=babybuddy.settings.test --noinput`: **42 testes passaram**.
Inclui sessão, autorização por modelo, criança inexistente, parâmetros inválidos,
figuras com ORM real, todos os endpoints e rotas/retorno clássico preservados.

`uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run typecheck --prefix frontend` e `npm run build` pelo mesmo prefixo uv: passaram.
Build final: aproximadamente 1,91 MB de cliente (615,55 kB gzip); a biblioteca
gráfica é lazy-loaded. Permanece o aviso de chunk acima de 500 kB e o aviso
preexistente de `css.devSourcemap`. Nenhum erro de build.

`uv run black --check` nos arquivos Python alterados e `git diff --check`: passaram.

## Outcome and limits

Implementado localmente; sem commit, push ou deploy nesta entrega. Nenhuma migração.
O catálogo mantém os 23 indicadores, mas a organização e os controles são próprios
do Nuxt. Não houve teste de carga com anos de registros: as consultas mantêm o
histórico completo para preservar os cálculos; otimização/paginação das séries é
um possível trabalho posterior. As capturas usam exemplos, não nova informação clínica.
