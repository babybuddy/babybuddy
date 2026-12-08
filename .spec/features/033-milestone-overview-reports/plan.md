# 033 — Technical Plan

Consulta compartilhada em reports.milestones reutiliza autorização e catálogo
core.milestones, consultando conquistas reais por criança/intervalo. Projeta
séries do contrato reports existente e registros normalizados para PDF.
Não usar a projeção de três meses para histórico: ela exclui conquistas antigas.
PDF domain não atribui horário a conquistas; render mantém todas, com escape.
Componente de resumo Vue separado usa API milestones existente e painel comum.
Android extrai cartões reutilizáveis da tela, adiciona resumo na visão geral,
segue clock/child e trata erro/loading sem gerar registros automaticamente.
Validar unidades com mocks ORM/API/clock, integração Django e render PDF; Android
somente Docker Jatobá. APIs legadas e modelos/migrations permanecem compatíveis.
