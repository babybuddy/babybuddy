# 029 — BMI Measurement Window

- Status: completed locally (application projection)
- Created: 2026-11-30

## Problem and objective

Estimar IMC mesmo quando peso e altura foram medidos em datas distintas, com
janela inclusiva de cinco dias antes ou depois, solicitada pelo usuário.
[Plan](plan.md) · [Tasks](tasks.md).

## Scope and requirements

- Combinar somente medidas válidas da mesma criança, com unidades conhecidas.
- Gerar estimativa nas datas de peso e também nas datas de altura sem peso válido.
- Priorizar mesma data, depois menor distância; empate favorece data anterior.
- Manter cada pesagem. Para altura sem peso no dia, usar última altura válida do
  dia; para peso de apoio no mesmo dia, preferir último horário e maior ID.
- Não gerar valores diários sem medida, nem combinar datas separadas por seis dias.
- Consulta calculada, sem persistir resultados nem substituir IMC manual existente.
- Relatórios limitam a saída ao período pedido, buscando apoio em ±5 dias.

## Decisions

A pergunta do usuário sobre juntar as tabelas em uma view foi respondida distinguindo
consulta calculada da aplicação de uma VIEW SQL física. Esta entrega reúne as fontes
em projeção de leitura compartilhada; nenhuma VIEW SQL nem migração foi criada.
Uma view SQL poderá expor também IDs, datas e distância das medidas, mas esse contrato
não foi implementado. Preservar tabelas originais e API legada de IMC manual.

## Acceptance and outcome

- [x] Janela inclusiva e simétrica, com limites de ±5 e exclusão em ±6 testados.
- [x] Prioridade, empate, múltiplas medidas e separação por criança testados.
- [x] Correções recalculam a consulta sem gravar IMC.
- [x] Cobertura unitária >=95% dos módulos alterados.

Implementado localmente; não publicado nem implantado.
