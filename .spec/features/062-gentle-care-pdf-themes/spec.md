# 062 — Gentle Care PDF Themes

- Status: implemented and tested locally; not published; browser review unavailable
- Created: 2026-12-07
- Code reference: `feature/diaper-brand-weight-limits`, `c0f600c2`, with local feature 061 changes

References: [plan](plan.md), [tasks](tasks.md).

## Objective

Criar um caderninho ilustrado da criança, acolhedor e fácil de entender. O usuário
rejeitou aparência comercial, gráficos genéricos e apenas recolorir o relatório.
Pediu inicialmente planejamento e depois explicitamente os PDFs imediatamente.
As propostas usam dados reais autorizados, sem modificar produção.

## Requirements

- Preservar o tema atual. Acrescentar azul e rosa, escolhidos pela pessoa,
  independentemente do sexo da criança. Mesmas informações nos dois novos temas.
- Cada infográfico responde uma pergunta: quais peitos e tempos; o que foi
  anotado de sono; quais medidas e datas; quais cuidados, descobertas e situações.
- Compor ilustração, dado e explicação. Não repetir histogramas por atividade,
  rankings de cuidados, metas, notas de saúde ou mostradores comerciais.
- Durações em horas/minutos/segundos; quantidades sempre identificadas pelo tipo
  e unidade. Tempo de mamada não determina leite ingerido.
- Conservar todos os registros de intercorrências no período, com data, horário,
  intensidade e observações. Não suavizar sua informação por causa do tema fofo.
- Medicamentos distinguem confirmação de dose dada, explicitamente não dada e
  ausência de confirmação. Não inferir adesão a partir da lista de medicamentos.
- Dados ausentes não significam zero cuidados. Informar datas das medidas e
  cobertura dos registros; não produzir conclusão clínica geral.

## Inspected data and observed gaps

Cópia autorizada de 07/12/2026: 119 mamadas, 28 registros de sono, 69 trocas,
5 banhos, 2 extrações, 1 tempo de bruços, 5 pesos, 2 alturas, 1 perímetro cefálico,
2 temperaturas, 49 administrações de medicamentos e 1 nota com 1 anexo.
Consulta complementar: 6 intercorrências, 5 tratamentos, 3 atividades
personalizadas, 2 conquistas na janela de marcos consultada, 16 tags, 1 timer,
estoque de fraldas e nenhum evento de calendário. Nenhum IMC persistido na cópia;
o PDF anterior contém IMC derivado. Catálogo não equivale a observação da criança.

A primeira cópia não incluía tratamentos, marcos e atividades personalizadas.
O calendário complementar associa as 49 administrações a tratamentos e inclui
3 doses explicitamente não dadas e 1 sem confirmação até a data final. Portanto,
não classificar essas administrações como avulsas por falta de vínculos na cópia.

As quantidades das duas extrações têm unidade vazia no detalhe exportado. A
proposta informa a limitação e não soma valores sem unidade confirmada. O anexo
da nota não foi interpretado. Estoque e timer são contexto operacional, não
indicadores de saúde; não ocupam o resumo principal. Tags complementam os
registros sem gerar categorias clínicas automaticamente.

## Visual proposal

Oito páginas: apresentação da criança; mamadas e descanso; crescimento e
descobertas; conforto e rotina; intercorrências; medicamentos; duas páginas
com comparação OMS de peso, comprimento/altura, perímetro cefálico e IMC. Fundo marfim,
paleta suave, ilustrações vetoriais próprias de ursinho, bebê, lua e cuidados.
Números diretamente relacionados às ilustrações, com unidades e legendas.
Essa foi a proposta inicial. A implementação agora oferece seletor e paginação
dinâmica, com uma página própria para o relógio de sono de 24 horas.

## Evidence and calculations

Somente contagens e somas dos registros, sem novos limiares clínicos. Mamadas
bilaterais contam uma vez em cada lado; seu tempo fica separado. Sono mostra
soma dos intervalos registrados e não média de sono diário. Datas igualmente
espaçadas na sequência ilustrada de pesagens são explicitadas na legenda;
não há previsão de crescimento. Período da proposta: 08/11 a 07/12/2026.

As referências de crescimento existentes permanecem documentadas nas features
028, 040 e 049. A [OMS](https://www.who.int/tools/child-growth-standards/standards)
publica métodos e referências, não uma pontuação geral da criança. Sua página de
[marcos motores](https://www.who.int/tools/child-growth-standards/standards/motor-development-milestones)
refere-se a seis marcos motores; não atribuir todos os itens do catálogo à OMS.
Fontes consultadas em 07/12/2026. As propostas não introduzem cálculo de percentil,
diagnóstico, classificação de febre, adequação alimentar ou limiar de desenvolvimento.

## Acceptance

- [x] Seletor atual/azul/rosa persistido por relatório, com compatibilidade antiga.
- [x] Conteúdo equivalente entre temas novos e autorização preservada em todas as fases.
- [x] Implementação usa serviços compartilhados, gettext e fontes locais; catálogos pt/pt_BR atualizados.
- [x] PDFs reais de 7 e 365 dias inspecionados; casos vazios e históricos longos cobertos por testes.
- [ ] Inspeção manual do seletor no navegador e de PDFs em idiomas extensos.
- [x] Testes unitários de comportamento novo >=95%; integração e regressões separadas.
- [x] Conferência visual dos PDFs entregues, sem sobreposição ou cortes.

## Scope boundary

Implementação local não substitui o renderizador publicado. Tema atual, dados,
contratos e trabalhos concorrentes de fraldas permanecem preservados. Seletor
implementado no Nuxt e API; publicação não realizada. Sem atualização de Android.

## WHO comparison retained

Correção solicitada pelo usuário: a modernização não pode perder comparações
OMS. Os quatro painéis reutilizam integralmente curvas e observações do snapshot
autorizado, P3/P15/P50/P85/P97, sem recalcular percentis. Posição da última medida
é determinada por comparação direta com as referências da mesma data; não
interpolar um percentil exato. Datas nos painéis OMS usam distância cronológica
real. Referência segue sexo/idade do snapshot, independentemente do tema.
Pontos fora da faixa P3–P97 continuam visíveis. IMC mantém a aproximação existente
com medidas até cinco dias apartadas; postura não presumida. Fonte e explicação
constam nos PDFs. Páginas oficiais dos quatro indicadores verificadas em
07/12/2026; proveniência das tabelas em `reports/data/README.md` e features 040/049.

## Authorized API integration and annual periods

Usuário solicitou integração na API, escolha de tipo e relatórios até um ano.
Contrato: `theme=current|blue|pink`, default `current`; `days` inteiro 1–365,
janela inclusiva terminando em `end_date`. Um ano significa 365 dias nesta opção,
não ano civil. Interface oferece 7, 30, 90, 180 e 365 dias. Migração aditiva
preserva relatórios existentes. Publicação não está incluída nesta solicitação.

## Sleep clock methodology

Usuário acrescentou relógio de 24 horas com média dos horários de dormir e
acordar, separando sono do dia e da noite, sempre pelos últimos 90 dias até a
data final do relatório, independentemente do período principal selecionado.

Fonte estatística verificada em 07/12/2026: [SciPy 1.18, circmean](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.circmean.html),
que referencia Mardia e Jupp, _Directional Statistics_ (1999), eq. 2.2.4.
Não é método ou recomendação da OMS, nem avaliação da adequação do sono.
É descrição dos horários registrados, sem população normativa ou faixa etária
clínica. Janela de 90 dias foi solicitada pelo usuário.

Converter cada horário local em segundos desde meia-noite e em ângulo
`2π * segundos / 86400`. Calcular início e fim separadamente por
`atan2(mean(sin(ângulo)), mean(cos(ângulo))) mod 2π`. Assim 23h e 1h têm média
0h, não 12h. Duração média é média aritmética dos segundos decorridos entre
instantes UTC. Horários usam fuso do relatório; respeitar DST na duração real.

Incluir sessões com início dentro da janela, concluídas até o menor entre fim
selecionado e instante da solicitação, e duração positiva. Exibir quantidade
excluída de sessões abertas, inválidas ou ainda não concluídas no corte; não
apagar registros. Não aplicar filtro estatístico de outliers. Separar pelo horário
local de início: dia [06:00,18:00), noite [18:00,06:00). A escolha final substitui
a proposta inicial de usar `nap`. Explicar a classificação na legenda.

Exigir duas sessões por grupo (decisão de produto) para informar médias.
Se a norma do vetor médio for menor que 1e-6, não apresentar horário médio
arbitrário. Exibir insuficiência/horários sem média definida. Mostrar início,
fim, duração média, contagem, janela e dias com registros. Arcos ilustram o
intervalo entre horários médios; não significam sono contínuo nem faixa de
probabilidade. Não usar a média para alegar preferência, saúde ou meta de sono.
Validar meia-noite, empates opostos, limites, fuso/DST, falta de dados e a
independência da janela de 90 dias em relatórios de 7 e 365 dias.

### Day/night visual refinement

Orientação posterior do usuário substitui a separação por marcação `nap`:
separar sono do dia e da noite e dividir a face do relógio com sol e lua.
Convenção de produto anunciada: dia [06:00,18:00), noite [18:00,06:00), pelo
horário local de início da sessão. Não é cálculo de nascer/pôr do sol, método
OMS ou recomendação de horários. Não fragmentar sessões na fronteira; informar
a regra e mostrar arcos que atravessam meia-noite quando ocorrer. Metade inferior
(6–18h) com sol; superior (18–6h) com lua. Rotular arco externo noturno e interno
diurno, além das cores. Testar explicitamente fronteiras 06:00 e 18:00.
