# 055 — Early Diaper Forecast

- Status: in progress
- Created: 2026-12-04

## Requirements

Decisão final explícita: média de até7dias, sem esperar completar7dias. Começar
na primeira troca. Dias restantes = saldo atual / média diária de trocas.
Usar histórico disponível quando menor que7dias, incluindo o dia corrente.
Preservar estoques e registros; cálculo compartilhado pela API/web/Android.
Substitui mínimo3dias/12registros e janela14dias da feature050. Não adicionar
requisito de24h/72h nem avisos de confiabilidade ou detalhamento da amostra.

## Method and evidence

Análise descritiva logística, sem interpretação clínica ou método OMS específico
identificado para estoque doméstico. Aplicável a qualquer criança cadastrada;
idade corrigida/postura não se aplicam. Referência aritmética verificada:
NIST Dataplot MEAN, manual de03/09/1996,
https://www.itl.nist.gov/div898/software/dataplot/refman2/ch2/mean.pdf.
Seja H o tempo desde a primeira troca não futura em horas:
D=max(1,min(7,H/24)). Contar trocas em [agora-7dias,agora]. Média=contagem/D;
autonomia=max(saldo,0)/média; término=agora+autonomia em dias de24h.
Sem registros recentes, não produzir data. Datas futuras ignoradas; dados completos
assumidos como na050. Não remover outliers nem alterar registros históricos.
A janela7dias e base de um dia para o primeiro dia parcial são escolhas de produto,
não recomendações NIST/OMS. Um registro no primeiro dia dá1/dia, sem extrapolar
segundos desde a primeira troca. Histórico inicial pode superestimar autonomia.

## Acceptance

- Primeira troca gera previsão; zero/futuro sem previsão.
  -24/48/168h, saldo negativo, lacunas e fusos testados deterministicamente.
- Contrato preservado; interfaces consomem cálculo do servidor.
- Unitários >=95% no código modificado; integração separada no Docker Jatobá.

## Outcome

Implementado e validado no Docker Jatobá:20unitários,100% da regra;14integrações
SQLite aprovadas (2casos PostgreSQL ignorados). Nenhuma mudança no ledger de
estoque. Nova regressão provaP47/M106, média preservada ao trocar tamanho e
baixa únicaM106→105. Implantação pública pendente.
