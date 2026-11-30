# 033 — Milestone Overview Reports

Status: completed locally; Android APK available. Created: 2026-11-30.

Integrar marcos na visão geral web/Android e nos relatórios e PDF da web.
Visão geral web: pendentes da janela existente com vencidos destacados no topo.
Android: somente pendentes dentro do período, mantendo a regra aprovada.
Relatórios: histórico de conquistas com data, descrição e fonte, sem perder
marcos cuja janela esperada terminou. PDF: todas as conquistas no intervalo
selecionado, sem inferir horário, atraso clínico ou ausência de desenvolvimento.
Permissões de marcos e definições personalizadas respeitadas; PDFs guardam
permissões para revalidação no download. Não alterar banco familiar.

Aceite: filtros por criança/data, vazio/erro/permissões, tradução, >=95% cobertura
unitária das alterações, integração de persistência, inspeção web/Android/PDF.

## Outcome

Resumo web/Android, histórico dedicado com filtros de 7/30/90 dias ou todos os
registros, exportação CSV e conquistas no PDF implementados. Sem migrações.
Web validada localmente; sem deploy/push. Android0.8.1+15 disponível na LAN;
teste em aparelho físico permanece pendente. Evidências em tasks.md.
