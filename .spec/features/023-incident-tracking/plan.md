# 023 — Technical Plan

Referência: [specification](spec.md).

## Proposed solution

Modelos Django próprios para situações e ocorrências, vinculados a Child.
Formulários validam entradas; casos de uso existentes de workspace cuidam de
permissões, transações, persistência e projeção. Handlers Ninja já tipados sob
`/api/v2/` expõem os recursos sem alterar as rotas DRF.
O Nuxt reutiliza listagem, formulário, escolhas diretas, confirmação e estilos.
Migração de dados inclui somente cinco situações iniciais. Tradução apenas dos
nomes originais conhecidos; nomes escritos pelo usuário permanecem literais.

## Impacts

- Migrações aditivas compatíveis com SQLite e PostgreSQL; nenhuma conversão.
- Exclusão de situação referenciada protegida por FK.
- Permissões view/add/change/delete de cada modelo; acesso a crianças necessário
  para ocorrências. Não introduzir acesso familiar ou permissões implícitas.
- Novo grupo de navegação e ícones explícitos reutilizados.
- Nenhum contrato de container, lembrete ou recomendação clínica alterado.

## Implementation sequence

1. Modelos, migração e formulários.
2. Catálogo workspace, histórico e interface compartilhada.
3. Traduções, testes unitários e de integração.
4. Verificação visual, documentação e evidências.

## Validation strategy

Testes de nomes/labels, defaults, formulários e permissões com mocks de ORM e
relógio. Integração separada para migração, CRUD, proteção de FK e API.
Cobertura dedicada inclui novos módulos de produção, migração e linhas alteradas
nas integrações compartilhadas; comandos `uv run` registrados em tasks.
Frontend: testes de ícones/navegação e formulários reutilizados, typecheck e build.
Navegador: cadastro e ocorrência em desktop/celular, claro/escuro, pt-BR/inglês.

## Risks and technical follow-ups

Checkout contém trabalho em andamento de outras funcionalidades. Preservar essas
mudanças e distinguir falhas preexistentes de regressões desta entrega.
