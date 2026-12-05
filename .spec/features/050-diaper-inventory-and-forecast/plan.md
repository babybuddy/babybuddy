# 050 — Technical Plan

## Responsibilities

Domínio puro em `core/diaper_inventory.py`: catálogo e previsão. Modelos relacionados
em `core/diaper_inventory_models.py`, registrados em core.models. Serviços de aplicação
com transações, movimentos e permissões em módulo próprio. Integração no save das
trocas para cobrir formulários, REST legado e Ninja; exclusão inclusive QuerySet
restaura via pre_delete com leitura do vínculo atual após bloqueio da criança dentro da transação Django. Clientes leem a mesma projeção Ninja.

Usar bloqueio da criança para serializar configuração/estoque/trocas, F expressions
para saldo; preservar SQLite/PostgreSQL. Migração apenas aditiva sem backfill de baixas.
Frontend usa componentes compartilhados, tema sem tokens novos e gettext do servidor.
Notificações reutilizam infraestrutura existente quando aplicável; Android deve
consumir previsão autoritativa, sem duplicar cálculo. Ler instruções do repositório
Android antes de alterações. Manter contratos legados.

## Validation

Unitários com dependências ORM/rede/relógio falsas; cobertura dedicada >=95%, incluindo
módulos novos e linhas alteradas. Integração para transações, FK, rotas e permissões.
Comandos via uv run. Inspeção clássica antes de alterar Nuxt; desktop/mobile e ambos
temas, estados vazio/erro/baixo/esgotado; testes e build Android conforme instruções.
