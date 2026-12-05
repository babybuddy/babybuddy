# 044 — Technical Plan

Reference: [specification](spec.md).

## Proposed solution

App Django `audit` com modelo independente e migração aditiva. `domain.py` compara
snapshots sem framework; contexto de execução usa ContextVar; infraestrutura ORM
serializa campos explicitamente autorizados, grava eventos e captura sinais.
Consultas aplicam autorização antes de acessar dados e projetam rótulos traduzidos.
Router Ninja em `/api/v2/audit/` oferece somente GET. Tela Nuxt reutiliza navegação,
AsyncState, Button e tokens de cores existentes.

Middleware de contexto fica após autenticação e antes da validação das sessões
pareadas. Requisições mutantes usam transação; respostas 500 marcam rollback.
Falhas de login continuam registradas. GETs públicos não passam a exigir banco.
Sinais de login/logout aceitam usuário explícito antes que o logout limpe a sessão.
Autenticação DRF informa conexão ao HttpRequest; pareamento informa app antes do
login. Modelos de auditoria não têm FKs para preservar identidades históricas.

Atualizações condicionais usam adapter com SELECT FOR UPDATE e a mesma operação
SQL original, lendo os valores efetivos após F expressions. Sem mudanças de
contratos de versão/idempotência. A lista de campos torna exclusões deliberadas,
não um filtro genérico de nomes de segredos.

## Implementation sequence

1. Modelo, registry, comparação, contexto, sinais, integração das gravações bulk.
2. Autorização e API de consulta, navegação e tela traduzida.
3. Testes unitários com mocks no ORM/relógio; integração em banco descartável.
4. Inspeção visual e atualização dos registros de evidência.

## Validation strategy

Cobertura unitária dos módulos novos de audit/API/frontend, incluindo migração e
arquivos não executados. Medição separada das linhas alteradas nos adapters
existentes; testes de integração não contam para 95%. Executar via `uv run`.
Integração: snapshots, update_fields, rollback, relações, cascatas, segredos,
autenticação, filtros, paginação e permissões. Regressão dos fluxos afetados.
Migrações verificadas em banco novo e upgrade com registro existente. UI com dados
fictícios, desktop/mobile, claro/escuro, vazio/erro e detalhes. Nenhum token real,
volume de produção, container ou contrato de deploy é alterado.
