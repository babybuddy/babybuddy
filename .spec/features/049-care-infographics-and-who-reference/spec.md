# 049 — Care Infographics and WHO Reference

Status: released 3.1.4; physical-device validation unavailable. Created: 2026-12-04.

Transformar cards de peso, altura e mamadas em infográficos no resumo, relatórios web, Android e PDF. Preservar narrativas e contratos anteriores. Destacar última medida, variação e extrapolação de 30 dias, e mediana, faixa central e percentil pessoal de mamadas nos 7 dias anteriores, com exclusões estatísticas explícitas.

Comparar medida de crescimento com P3–P97 das tabelas diárias OMS já utilizadas pelos gráficos, por sexo cadastrado e idade na medição. Não confundir essa faixa descritiva com diagnóstico, nem P3/P97 com −2/+2 escores-z. Indicar abaixo/dentro/acima da faixa, unidades e fonte. Peso isolado não classifica sobrepeso. Exibir idade corrigida quando aplicável e pressuposto de postura para comprimento/altura. Dados ausentes ou idade fora da tabela: referência indisponível com motivo, sem extrapolação.

Critérios: mesmos valores nos três canais; limites inclusivos; sem alteração de registros, banco, permissões ou temas globais; tradução gettext; testes e cobertura unitária >=95% de código novo/alterado; PDF renderizado e inspeção visual web/Android quando ambiente disponível.

## Updated breastfeeding scope — 2026-12-04

O usuário substituiu as 15 mamadas pelos 7 dias anteriores à última mamada e
solicitou desconsiderar pontos fora da curva. A janela é móvel de 168 horas,
limite inferior inclusivo, ancorada no término da última mamada concluída até a
data do relatório. Excluir somente a própria mamada atual da amostra; considerar
todas as anteriores elegíveis, sem limite de quantidade. Manter dados originais.

Calcular Q1/Q3 na amostra original; desconsiderar valores estritamente fora de
[Q1−1,5×IQR, Q3+1,5×IQR], uma única passagem. Recalcular mediana, quartis,
percentil e limites na amostra retida. Exibir quantidade utilizada e excluída.
A mamada atual é sempre avaliada, nunca removida pelo filtro. Para menos de
quatro anteriores ou IQR=0, não aplicar filtro: proteção técnica conservadora,
não um limiar clínico ou garantia de suficiência da amostra.

Card: última duração, mediana dos 7 dias e faixa central Q1–Q3. Percentil nos
detalhes. Se Q1=Q3, omitir a barra de amplitude zero e manter valores/texto.

## Scientific basis and provenance

Consultado em 2026-12-04. Regras de evidência acrescentadas ao AGENTS.md dos dois
repositórios por solicitação explícita do usuário.

- WHO Child Growth Standards (2006), tabelas diárias oficiais de peso por idade
  e comprimento/altura por idade: 0–1856 dias, meninos/meninas, kg/cm, P3/P97.
  Links no README dos dados e na documentação de PDF. Faixa descritiva inclusiva,
  não equiparada aos limiares clínicos −2/+2 z. Exibição em unidades preferidas
  usa os fatores existentes kg/g/lb e cm/in. Idade corrigida preserva convenção
  do projeto quando a data prevista é posterior ao nascimento, identificada na
  interface; não é apresentada como nova recomendação da OMS.
- [OMS: Infant and young child feeding](https://www.who.int/data/nutrition/nlis/info/infant-and-young-child-feeding): livre demanda. Não define percentil clínico de duração, janela de 7 dias ou filtro IQR para mamadas. Esses resultados são explicitamente estatísticas pessoais; duração não determina ingestão/adequação.
- [NIST/SEMATECH e-Handbook, Box Plot, §1.3.3.7](https://www.itl.nist.gov/div898/handbook/eda/section3/boxplot.htm): mediana, faixa central Q1–Q3 e fences Q1−1,5×IQR/Q3+1,5×IQR. O NIST identifica outliers; a exclusão somente da comparação é opção solicitada pelo usuário, não uma recomendação clínica de apagar registros.
- [R stats: Sample Quantiles, type 7](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/quantile.html), que cita Hyndman e Fan (1996), The American Statistician50(4),361–365, DOI10.1080/00031305.1996.10473566. Interpolação inclusiva: índice (n−1)p, interpolação linear dos valores adjacentes ordenados; p=0,25/0,5/0,75. Fórmula documentada e testada; seleção do tipo7 não implica superioridade clínica.
- Percentil descritivo com empates:100×(quantidade menor +0,5×quantidade igual)/n, após filtro. Não confundir com os percentis populacionais OMS.
- Variação de crescimento e extrapolação existentes: delta=última−anterior,
  taxa=delta/dias, percentual=100×delta/anterior, estimativa=última+30×taxa.
  É aritmética descritiva de dois pontos, explicitamente não uma previsão OMS
  nem meta clínica. A janela de30 dias também é escolha de produto preexistente.
