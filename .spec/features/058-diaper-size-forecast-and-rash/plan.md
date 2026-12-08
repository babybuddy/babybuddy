# 058 — Technical Plan

Regras puras em core.diaper_size_forecast, adaptador autorizado em
core.diaper_size_services. Schema Ninja tipado integra summary existente.
Modelo, migração aditiva e formulário Django preservam registros existentes.
Read model expõe detalhe traduzido; clientes genéricos recebem opções radio.
Flutter integra campo direto e card consumindo cálculos do servidor.
Testes unitários simulam ORM/permissões; integrações exercitam formulário,
API, banco, serialização e operações offline. Executar uv run no Docker Jatobá.
Medir arquivos novos e linhas alteradas de módulos existentes separadamente.

Correção solicitada em 05/12/2026: remover a expiração/corte de 30 dias desta
previsão, sem mudar a tendência compartilhada dos relatórios. Campos antigos
horizon_days e valid_until ficam nulos; status estimated informa data/dias.
Preservar estados sem amostra, sem crescimento e limite já alcançado. Guardar
apenas a capacidade representável de date contra overflow. Verificar a projeção
de 84 dias em unidade, endpoint real e widget; atualizar os catálogos do app.

Reutilizar estimate_on no cálculo de tamanho e em growth_metrics, habilitando
a nova métrica somente para Peso em growth_insight. Contrato InsightMetric
existente, sem novo endpoint. Localização gettext; consumo automático no renderer
Flutter de Peso. Validar regressões unitárias, relatório com permissão de peso
sem permissão de fraldas, ausência de novas medições e contrato HTTP do app.
