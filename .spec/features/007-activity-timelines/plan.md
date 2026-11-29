# 007 — Plano técnico

Referências: [spec](spec.md), [tarefas](tasks.md).

Nova projeção de leitura em dashboard/activity_charts.py: validação de período
(até 31 dias), permissão por criança/modelo, interseção dos intervalos e timers
ativos associados à criança. Router Ninja separado em /api/v2/activity-charts/.
Sem alterar tabelas, migrations ou contratos DRF; endpoint anterior preservado.
Metadados de tipos/cores vêm do backend, com override de settings.

Frontend: funções puras em lib/activityCharts.ts para limites locais, recorte,
empilhamento, varredura de intervalos e geometria SVG. Tipos e metadados separados.
Composable gerencia HTTP, relógio e concorrência de respostas. Componentes de
renderização recebem projeções por props, sem conhecer API ou modelos Django.
ChartFrame, ChartLegend, ChartTooltip, DateNavigation, ActivityIcon e ThemeToggle
compartilhados; quatro gráficos independentes e ActivityCharts como composição.
SVG e CSS nativos, sem biblioteca de gráficos ou serviço externo.

Testes puros com intervalos reais, limites, soma de percentuais e meias-noites;
unitários ORM com mocks, integrações de autorização/filtros/contrato. Vitest cobre
componentes reais, interação, tema, relógio e respostas fora de ordem. Medir todos
os arquivos em .coveragerc.unit e vitest.config.ts, separadamente de integração.
Build/testes pesados no Docker remoto do Jatobá. Deploy por digest com backup online
do SQLite do k3s; manter PVC e verificar contagens antes/depois.

## Revisão visual e localização — somente planejada

Usar a referência preservada na spec para ajustar TimelinePlot e seus wrappers
diário/semanal, compartilhando escala, espaçamento, barras e marcadores. Preservar
o processamento puro de recorte e sobreposição; alterar apenas a geometria que
for necessária e cobrir suas mudanças com testes. Cores e ordenação ficam na
projeção de metadados, com o mesmo contrato para todos os gráficos.

Auditar as strings e formatações de todo o frontend, inclusive componentes SVG,
menus e estados. Usar os catálogos Django existentes e transportar mensagens no
contrato de sessão; idioma/fuso ativos devem chegar aos formatadores compartilhados
e às requisições. Manter cálculo de duração separado de sua apresentação traduzida.
Sem traduções ad hoc ou um segundo dicionário português dentro dos componentes.

Testar pt-BR e inglês com relógio e sessão controlados, incluindo interpolação,
plurais, unidades, percentuais e textos acessíveis. Conferir a referência no
navegador com dados reais em desktop/celular e todos os temas expostos. Os testes
da entrega inicial não substituem essa validação da revisão. Nenhum novo endpoint
ou alteração de persistência está definido por esta revisão documental.
