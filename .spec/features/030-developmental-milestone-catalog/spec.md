# 030 — Developmental Milestone Catalog

- Status: completed — documentation only
- Created: 2026-11-30
- Updated: 2026-11-30
- Priority: user requested
- Code reference: `master`, `344d70e60645c6512cdda290f2365865c2f88897`; checkout com alterações preexistentes.

Related documents: [technical plan](plan.md), [tasks](tasks.md), [catalog](catalog.md).

## Problem and objective

Preparar uma tabela internacional de marcos do desenvolvimento, preservando
período de referência, fonte, texto inglês e tradução pelo mecanismo existente.
O catálogo permite revisar os dados antes de integrá-los ao Baby Buddy.

## Scope

- Catálogo documental inicial com 58 registros de cinco instituições: Brasil,
  OMS, CDC, UNICEF e Healthdirect Australia.
- Cobertura: quadro brasileiro 0–6 meses, seis marcos OMS, listas CDC de 4 e 6
  meses, seis itens UNICEF aos 6 meses e cinco faixas motoras australianas.
- Inglês editorial e tradução proposta pt-BR, com identificadores estáveis.
- Fontes, versões disponíveis, localizadores e semântica das idades explícitos.
- Fora desta entrega: modelos, migrations, endpoints, telas, registro por criança
  e instalação das traduções. Não representar esta documentação como funcionalidade
  disponível na aplicação. Expansão para todas as idades permanece futura.

## Current behavior and sources

- `.spec/README.md`, `.spec/arquitetura.md`, índice e template consultados.
- `dashboard/workspace/i18n.py` usa Django gettext com textos ingleses como chaves
  para mensagens compartilhadas com o Nuxt.
- `locale/pt_BR/LC_MESSAGES/django.po` é o catálogo existente de português brasileiro.
- Fontes oficiais e localizadores constam de `catalog.md`; página brasileira 81
  conferida em imagem para confirmar as faixas coloridas.
- Nenhum fluxo de marcos existente foi presumido ou alterado.

## Requirements

| ID    | Expected behavior                                                                           |
| ----- | ------------------------------------------------------------------------------------------- |
| RF-01 | Cada registro contém código, período, fonte, inglês e proposta pt-BR.                       |
| RF-02 | Diferenciar faixa de avaliação, janela de aquisição, até uma idade e referência descritiva. |
| RF-03 | Preservar referências distintas, sem combinar períodos ou habilidades automaticamente.      |
| RF-04 | Usar gettext existente e documentar a extração de literais antes da integração.             |
| RF-05 | Informar cobertura e limitações, sem prometer catálogo exaustivo ou diagnóstico.            |

## Acceptance criteria

- [x] CA-01: 58 linhas com códigos únicos e todos os campos documentais preenchidos.
- [x] CA-02: todas as fontes resolvem para URLs oficiais e localizadores descritos.
- [x] CA-03: seis janelas OMS e dezesseis faixas brasileiras conferidas.
- [x] CA-04: contrato gettext distingue código, msgid e msgstr; extração futura explícita.
- [x] CA-05: escopo documental e cobertura por fonte explícitos.
- [x] CA-06: validação documental registrada em tasks.md.

## Decisions and open questions

| Date       | Decision or open question                            | Rationale / status                    |
| ---------- | ---------------------------------------------------- | ------------------------------------- |
| 2026-11-30 | Uma linha por marco e referência                     | Fontes não são intercambiáveis.       |
| 2026-11-30 | Inglês como msgid, português no catálogo             | Compatível com o código inspecionado. |
| 2026-11-30 | Entrega documental inicial                           | Pedido atual é montar a tabela.       |
| 2026-11-30 | Revisão editorial, expansão etária e idade corrigida | Pendências para a integração futura.  |

## Outcome

Entregue `catalog.md` com 58 linhas, cinco instituições, procedência e contrato de
tradução. Validação estrutural passou. Não foram alterados código executável,
banco de dados, traduções instaladas ou interface. A conclusão refere-se somente
a este catálogo inicial; integração e expansão não foram executadas.

Subsequent implementation: [Developmental Milestone Tracking](../031-developmental-milestone-tracking/spec.md)
integra este catálogo ao aplicativo, mantendo o recorte documental desta entrega.
