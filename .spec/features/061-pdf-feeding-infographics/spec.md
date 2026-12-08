# 061 — PDF Feeding Infographics

- Status: completed in isolated validation
- Created: 2026-12-07
- Code reference: c0f600c2, feature/diaper-brand-weight-limits; alterações concorrentes preservadas.

## Problem and scope

Pedido confirmado: melhorar somente o PDF. Mostrar peito mais utilizado, tempo por
peito, durações legíveis e identificar o conteúdo dos volumes. Preservar endpoints,
permissões, dados originais, preferências de unidades e interface web/Android.

## Rules and evidence

Inspecionados Feeding.method, feeding_summary, feeding_summary_queries e pdf/feeding.
Não existe cronômetro separado por peito em mamadas bilaterais. Mostrar três grupos
mutuamente exclusivos (esquerdo, direito, ambos) para duração; nunca dividir o tempo
bilateral. Para frequência por peito, uma mamada bilateral participa uma vez de cada
lado; explicitar essa regra. Maior frequência determina o destaque, com empate
explícito; não é recomendação de qual peito usar.

Análise descritiva, sem método ou meta clínica da OMS para preferência de lado.
Referência estatística verificada em 2026-12-07: NIST/SEMATECH e-Handbook of Statistical
Methods, seção 1.3.3.14, edição web consultada:
https://www.itl.nist.gov/div898/handbook/eda/section3/eda33e.htm
Contagem por categoria; barras proporcionais ao maior valor, sem limiares clínicos.
População: registros da criança selecionada, qualquer idade. Sem correção de idade,
comparação populacional ou inferência de leite ingerido pelo tempo.

Duração = soma de max(0, min(fim, limite final) - max(início, limite inicial)), em
segundos UTC. Contagens e quantidades incluem inícios no período [início, fim).
Unidades canônicas: litro e grama, convertidas pelas preferências existentes.
Volumes separados por tipo de alimentação, nunca misturar peso com volume; porções
substituem o total da refeição para evitar duplicação. Dados ausentes permanecem
ausentes; valores não finitos/negativos e unidades desconhecidas não entram na soma.
Não excluir outliers temporais nem remover histórico. Uma observação basta para
apresentar contagem/duração, sem interpretar adequação. Períodos 7/30/90 dias são
opções de produto. Durações exibem horas/minutos/segundos, arredondadas ao segundo.

## Acceptance

- [x] Barras de frequência, destaque do peito mais usado/empate e tempo exclusivo por lado.
- [x] Tempo bilateral separado e ressalva explícita; ausência de dados sem líder inventado.
- [x] Quantidades identificadas por tipo e unidade; snapshots antigos continuam renderizando.
- [x] Tradução pt-BR e gettext; texto escapado, sem vazamento de HTML.
- [x] Unitários >=95% do código alterado, integração separada, PDFs sintéticos inspecionados.

## Final visual scope

O usuário esclareceu que o problema é estético e questionou a necessidade do
gráfico de horários. O PDF final não exibe esse gráfico nem a frase genérica da
faixa com mais registros. Preservar os demais gráficos e dados; não introduzir
outra análise para preencher o espaço. Inspecionar a composição do PDF renderizado
com dados reais antes de entregar a revisão. Remoção coberta por regressão.

## Complete incident history

O usuário apontou a ausência de intercorrências. A exportação de teste omitia os
recursos incidents/incident-types, embora o PDF já consultasse Incident.
Corrigir a cópia autorizada e apresentar todas as intercorrências do período em
tabela com data/hora no fuso do relatório, situação, intensidade informada e notas.
Não limitar a cinco registros nem truncar notas no detalhamento. Intensidade vazia
continua não informada. Preservar core.view_incident, filtro de criança e período.
Snapshots antigos sem campos estruturados continuam mostrando o texto disponível,
sem inventar horário ou intensidade. A seção usa tabela, sem gráfico de frequência.
