# Technical Plan

Workflow invoca bash deploy/release/trigger.sh. URL via stdin do curl, sem exposição
em argv ou logs; timeout de conexão/total, resposta descartada, aceitar apenas 2xx.
Teste executa script real com curl falso e DEBUG trap para medir linhas executáveis.
Build/tag e monitoramento da publicação permanecem no workflow existente.
