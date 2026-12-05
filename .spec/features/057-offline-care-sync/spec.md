# 057 — Offline Care Synchronization

- Status: published as API 3.4.0
- Created: 2026-12-05
- Code reference: master, 8a961fa2fe05fdf32ba273cf8d99575422cbd2c6 + alterações locais

## Problem and objective

O usuário confirmou consulta e registro offline no Android e autorizou alterações
no aplicativo e na API. Em 05/12/2026, autorizou também publicar API e app.
Complementa a feature057 do
projeto irmão babybuddy-for-android.

## Requirements

- Operações com X-Operation-Key têm recibo durável por usuário e chave UUID;
  mesma chave/payload retorna resultado original, conteúdo diferente conflita.
- Mutação e recibo pertencem à mesma transação; preservar compatibilidade das
  requisições legadas sem esse cabeçalho e os controles de sessão/CSRF/permissão.
- Edições gerais offline verificam revisão de campos/anexos antes de sobrescrever.
- Contagens aceitam início explícito passado, com data consciente de fuso.
- Sessão informa identidade numérica e capacidade de sincronização para o app.
- Testes de unidade isolados >=95% no código novo; integrações separadas incluem
  repetição, conflito, rollback, concorrência e SQLite/PostgreSQL.

## Outcome

Implementação, validação automatizada e implantação da API 3.4.0 concluídas.
Sessão, capacidades offline e consulta de recibo autenticada conferidas no servidor.
Funcionamento offline no aparelho ainda precisa de validação física.
A migração de recibos não remove nem converte dados existentes.
