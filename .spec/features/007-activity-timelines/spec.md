# 007 — Activity Timelines

- Estado: especificada — revisão visual pendente; base inicial implementada.
- Criada em: 2026-11-29.

Referências: [plano](plan.md), [tarefas](tasks.md).

## Objetivo

Substituir o gráfico simples de contagens por Daily Timeline, Weekly Timeline,
Radial Timeline e Time Distribution. Usar dados reais e componentes reutilizáveis
como base da migração dos demais fluxos para o frontend Nuxt.

## Requisitos

- Quatro componentes independentes: barras/marcadores por tipo e por dia, anéis
  concêntricos e rosca com duração/percentual e tempo não registrado.
- Datas e navegação semanal, cores dinâmicas consistentes, legenda e tooltip
  reutilizáveis; acessíveis por mouse, foco de teclado e toque.
- Sobreposições empilhadas nas linhas/aneis; na rosca contar cada instante uma vez
  e atribuir sobreposição (inclusive do mesmo tipo) à categoria simultânea.
- Recortar atividades na meia-noite local; timers ativos usam horário atual do
  servidor, sem inferir tipo pelo nome. Pontuais não contribuem para duração.
- Não atribuir horário fictício a pesos/alturas e outras medições sem horário;
  mostrar essas medições em lista separada.
- Buscar todos os registros do período autorizado; não usar o limite de 500 do
  histórico geral para cálculos. Um bebê por análise para não misturar tempos.
- Temas claro/escuro/sistema, layout responsivo e ícone de fralda reutilizável.
- Testes unitários >=95% por arquivo novo/alterado e verificação no k3s.

## Decisões

Semana de segunda a domingo. Dias comuns têm 24h; em mudanças de horário de verão
considerar o tempo real do dia (23/25h), com indicação explícita, sem fabricar horas.
O relógio segue os instantes do dia em sentido horário; ticks refletem o fuso local.
A migração completa de formulários fica como direção das próximas entregas; esta
feature implementa os gráficos e componentes compartilhados no frontend novo.

## Visual reference — revisão de 29/11/2026

![Referência fornecida para as timelines diária e semanal](references/daily-weekly-reference.png)

A imagem define a composição esperada, substituindo o visual inicial como alvo
de aceite. Esta revisão é somente documental; ainda não foi aplicada no frontend.

- Cards de cantos arredondados, título e data contextual, com área do gráfico
  compacta e pouco espaço vazio entre as linhas.
- Eixo de horários no topo, com divisões regulares de quatro horas em dias comuns:
  00h, 04h, 08h, 12h, 16h, 20h e 24h na apresentação em português.
- Diária: nome de cada atividade à esquerda, faixas horizontais neutras e barras
  arredondadas, mais espessas e legíveis, posicionadas pelo início e término reais.
  Eventos pontuais usam pequenos traços verticais arredondados.
- Semanal: uma linha por dia, nomes abreviados à esquerda, barras coloridas na
  mesma escala de horários e pontos para eventos pontuais, como na referência.
  Usar subfaixas apenas quando necessário para não ocultar eventos simultâneos;
  não copiar sobreposições visuais que impeçam selecionar uma atividade.
- Paleta de referência: sono violeta, mamada verde, fralda amarelo/laranja,
  banho azul e remédio rosa. Definir cores e ordem nos metadados compartilhados,
  nunca dentro de cada componente; manter consistência entre os quatro gráficos.
- Os tipos e registros da imagem são ilustrativos. Não criar registros fictícios,
  inventar durações nem adicionar um modelo de banho apenas para reproduzi-la.
  Exibir os tipos realmente disponíveis e autorizados no sistema.
- Preservar tooltip, ícone de fralda, navegação semanal, recorte na meia-noite,
  timers em andamento e tratamento de dias sem dados. As regras de horário de
  verão continuam válidas, sem forçar um dia de 23/25h a ter 24h de duração.
- A referência escura orienta a geometria; não determina tema escuro obrigatório.
  Os temas disponibilizados devem cobrir toda a interface, conforme AGENTS.md.
- No celular, manter rótulos e marcas legíveis, sem overflow da página. A área
  temporal pode ter rolagem interna quando necessária.

## Internationalization — requisito transversal

Todos os textos devem passar pelo sistema de tradução existente: títulos, menus,
nomes de atividades, legendas, tooltips, botões, campos, avisos, erros, estados
vazios e rótulos de acessibilidade. Chaves de origem em inglês, traduções nos
catálogos Django e consumo pelo frontend; sem textos portugueses fixos no código.

Datas, dias da semana, horas, durações, números e percentuais usam o idioma ativo
e o fuso da sessão. Traduzir unidades, plurais e frases com interpolação, sem
montar frases pela concatenação de fragmentos. Não fixar pt-BR em requisições,
en-GB nos eixos ou abreviações como h/m fora da estratégia de localização.
Notas e nomes livres cadastrados pelo usuário permanecem como foram escritos.

## Aceite da revisão — pendente

- [ ] Diária e semanal reproduzem a composição compacta e as marcas da referência
      usando os dados reais, sem perder duração, interação ou simultaneidade.
- [ ] Cores e ordenação vêm de metadados, reutilizados entre os quatro gráficos.
- [ ] Não há textos de interface fora do sistema de tradução, inclusive em SVG,
      tooltips, mensagens e atributos acessíveis.
- [ ] Verificar português brasileiro e inglês, incluindo mudança de idioma,
      datas, dias da semana, durações, plurais e percentuais.
- [ ] Comparação visual desktop/celular e revisão de todos os temas disponibilizados
      registradas separadamente dos testes unitários; cobertura do código alterado >=95%.
