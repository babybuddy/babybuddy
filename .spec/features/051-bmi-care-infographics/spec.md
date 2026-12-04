# 051 — BMI Care Infographics

Status: released; physical-device verification unavailable. Created: 2026-12-04.

Adicionar card de IMC estimado ao resumo, relatório IMC e PDF, web/Android.
Reutilizar cálculo existente: peso kg / (comprimento ou altura m)², arredondado
para duas casas. Pareamento da mesma criança por data mais próxima até cinco dias,
priorizando mesmo dia e passado no empate, última altura válida do dia.
Janela de cinco dias é escolha preexistente do produto, não método recomendado
pela OMS. Mostrar valores/fontes/datas, sem alterar IMC manual nem gráficos antigos.
Somente medidas até a data de corte; nenhum registro futuro deve influenciar PDF.
Exigir permissões de peso E altura; snapshots guardam ambas para revogação.

OMS Child Growth Standards (2006), IMC por idade/sexo, tabelas diárias já incluídas
em reports/data, 0–1856 dias; faixa descritiva P3–P97, sem diagnóstico nem cortes
adultos. Fonte acessada2026-12-04:
https://www.who.int/toolkits/child-growth-standards/standards/body-mass-index-for-age-bmi-for-age
Metodologia de postura:
https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/body-mass-index-for-age/bmi-boys-2-5-zscores.pdf
Comprimento deitado até730 dias, altura em pé após; postura não registrada impede
correção automática de0,7cm, limitação explícita. Idade corrigida preserva convenção
existente pela data prevista quando posterior ao nascimento; não é nova recomendação.
Sem sexo/idade/tabela: referência indisponível. Sem par válido: estado vazio.
Não prever IMC futuro nem excluir medidas antropométricas como outliers de mamadas.

Critérios: cálculo compartilhado entre canais; fontes visíveis; tradução completa;
testes >=95% de linhas alteradas; PDF e cards com quatro seções verificados.
