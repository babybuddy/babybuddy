# 058 — Diaper Size Forecast and Rash

- Status: deployed as API 3.5.3; Android 3.6.2+50 published; physical validation pending
- Created: 2026-12-05
- Autorização: usuário autorizou implementar app e API após proposta da feature059 Android.

## Scope

Adicionar `rash_severity` opcional em DiaperChange, formulário, API legada e
projeção do Diário. Valores vazio/mild/moderate/severe; omissão em edição preserva
valor antigo, vazio explícito limpa. Histórico existente permanece não informado.
Ampliar `children/{id}/diaper-inventory/` com `size_forecast` opcional, somente
revelando peso quando houver core.view_weight. Estoque e seu consumo não mudam.

## Method and sources

Referências consultadas em 05/12/2026:

- Pampers Brasil, tabela geral de tamanhos, atualização 21/10/2026:
  https://www.pampers.com.br/bebe/trocando-fralda/como-saber-qual-tamanho-de-fralda-usar
- Huggies Brasil, navegação oficial por tamanho (sem versão editorial):
  https://www.huggies.com.br/fraldas
- Média aritmética: NIST/SEMATECH e-Handbook, Measures of Location §1.3.5.1:
  https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm

Tabelas brasileiras gerais por tamanho, em kg; não misturar tabelas de pants,
piscina ou mercados diferentes. Média simples por limite disponível, peso igual
para cada fonte. Não duplicar uma marca por ter várias linhas. Não informado
não entra como zero. Referência descritiva de planejamento de compra; não é
faixa clínica nem garantia de ajuste. Conferir a embalagem e o ajuste da fralda.

| Tamanho | Pampers min–max | Huggies min–max | Média min–max kg |
| ------- | --------------- | --------------- | ---------------- |
| RN      | — / 4           | não informado   | — / 4            |
| RN+     | — / 5           | não informado   | — / 5            |
| P       | 5–8             | 3,5–6           | 4,25–7           |
| M       | 6–10            | 5,5–9,5         | 5,75–9,75        |
| G       | 9–13            | 9–12            | 9–12,5           |
| XG      | 11–15           | 12–15           | 11,5–15          |
| XXG     | 14–18           | 14–18           | 14–18            |

RN/RN+ têm só um máximo disponível, identificado pelas fontes retornadas.
Catálogo existente termina em XXG; não inventar tamanho posterior.

Reutilizar a tendência descritiva existente em reports.care_analysis.growth_change:
`r = (peso_final - peso_anterior) / dias_entre_medidas`;
`peso_estimado_hoje = peso_final + r * dias_desde_medida`;
`dias_ate_limite = ceil((maximo_medio - peso_estimado_hoje) / r)`.
Duas últimas datas distintas válidas, sem medidas futuras, última por PK em
empates de data (mesma ordenação do relatório). Unidades kg/g/lb normalizadas
pelo módulo compartilhado. Valores não finitos, não positivos e unidades
desconhecidas são excluídos sem remover registros. Sem exclusão estatística
adicional de outliers; não há intervalo de confiança calculado.

Sem corte de prazo futuro e sem expiração por idade da última pesagem, conforme
correção explícita solicitada em 05/12/2026. Amostra insuficiente, projeção não
positiva, ganho nulo/negativo e limite aberto recebem estados explícitos. Se limite já atingido, não inventar data passada. Idade corrigida e
sexo não entram na extrapolação de pesos observados. A projeção não é método
OMS: não há método OMS adotado para prever tamanho comercial de fraldas; não
apresentar esta extrapolação como crescimento previsto pela OMS. Idade não
substitui peso nem modifica os rótulos comerciais. Assadura é observação do
cuidador, sem diagnóstico automatizado ou associação inferida com tamanho.

## Acceptance

API/formulário compatíveis, edição preservada, constraints, idempotência offline,
permissões e cálculos cobertos por testes. Cobertura unitária >=95% do código
novo/alterado medida separadamente da integração. SQLite e PostgreSQL isolados;
Docker Jatobá para todas as execuções. Publicação posteriormente autorizada em
05/12/2026; evidências de implantação e atualização em tasks.md.

## Correção da previsão — 05/12/2026

Removidos o corte de 30 dias e o bloqueio de pesagens antigas. O modelo é a mesma
reta definida pelas duas últimas datas distintas; não foi adotada curva de
crescimento clínica. A estimativa é recalculada com novas medidas.
Referência matemática conferida: NIST/SEMATECH e-Handbook, seção 4.1.4.1,
https://www.itl.nist.gov/div898/handbook/pmd/section1/pmd141.htm, consultada em
05/12/2026. Aqui há apenas dois pontos, sem ajuste multiponto ou intervalo de
confiança. A hipótese de ritmo constante pode perder precisão ao extrapolar;
essa limitação deve informar a estimativa, não impedir sua apresentação.
Mantidos horizonte/validade no contrato como nulos para indicar ausência de
corte. Datas além da capacidade do tipo date recebem invalid_trend.
Android destaca uma previsão de troca, sem as datas intermediárias de pesagem.
Sem alterações na previsão de término do estoque nem na tabela de tamanhos.

## Peso estimado na área de Peso — 05/12/2026

Solicitação explícita: peso estimado deve estar na tela de Peso. A previsão de
tamanho continua usando o mesmo valor internamente. Extrair a avaliação da reta
para reports.care_analysis.estimate_on e usá-la nos dois contextos, preservando
a fórmula e as fontes já documentadas. No relatório de peso, avaliar na data
consultada, que é hoje no app; respeitar a unidade do perfil e as permissões do
relatório. Acrescentar Estimated weight às métricas existentes, separado de
Latest measurement, sem inserir Weight nem incluir estimativa na série medida.
Nenhuma dependência de cadastro, tamanho ou permissão de fraldas para ver Peso.
O gráfico, comparações e projeções preexistentes permanecem disponíveis.
