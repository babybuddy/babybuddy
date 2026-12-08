# 024 — Incident and Activity Reports

Status: completed and deployed to the isolated Jatobá preview. Created: 2026-11-30.

## Problem and objective

Adicionar relatórios de intercorrências e atividades personalizadas à área existente.

## Scope

Contagens diárias por situação, contagens de atividades concluídas e duração diária
por atividade/categoria histórica. Seleção de criança, período, tabela e exportação
reutilizam os componentes existentes. Não incluir atividades abertas, inferências
clínicas, dados fictícios na base familiar ou alteração do histórico.

## Acceptance criteria

- Permissões específicas e visualização de criança exigidas antes das consultas.
- Duração real repartida à meia-noite no fuso ativo, inclusive DST; duração zero válida.
- Catálogo e gráficos/tabelas localizados, temas e estados vazios consistentes.
- Unidades >=95%, integração real e inspeção visual registradas em tasks.md.

## Outcome

Três relatórios entregues, sem migrações; evidências e limites em [tasks.md](tasks.md).
