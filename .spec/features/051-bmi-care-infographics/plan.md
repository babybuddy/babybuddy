# Technical Plan

Domínio reports.measurements expõe observações com proveniência, mantendo contrato
calculated_bmi. Serviço consulta peso/altura até corte e apresentação gera contrato
aditivo kind=bmi. Referência usa CSV OMS existente. Componentes web/Android/PDF
já aceitam seções genéricas e ícones BMI; sem duplicação de cálculo nos clientes.
Relatório IMC recebe insights somente com ambas permissões. Snapshot registra
peso e altura, nunca permissão fictícia de IMC calculado. API v2 permanece igual.
Testes determinísticos com ORM/tabelas simulados; integração separada comprova
permissões/corte/snapshot, regressão dos gráficos antigos e visual dos quatro cards.
