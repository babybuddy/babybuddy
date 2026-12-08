# 031 — Developmental Milestone Tracking

- Status: completed locally
- Created: 2026-11-30
- Updated: 2026-11-30
- Priority: user requested
- Code reference: `master`, `344d70e60645c6512cdda290f2365865c2f88897`, com alterações preexistentes preservadas.

Related documents: [technical plan](plan.md), [tasks](tasks.md), [catalog](../030-developmental-milestone-catalog/catalog.md).

## Problem and objective

Exibir os marcos previstos para a criança e o dia escolhido; permitir registrar
uma conquista e destacar em vermelho, no topo, referências cujo período terminou
sem observação registrada naquela data.

## Scope

- Página Nuxt `#/milestones`, integrada ao seletor de criança e menu existentes.
- Catálogo inicial de 58 itens, inglês extraível por gettext e tradução pt-BR.
- Mês anterior, mês selecionado e mês seguinte do calendário. Exemplo: 15/11/2026
  mostra 01/10/2026 a 31/12/2026, além dos vencidos ainda não observados.
- Períodos que intersectam a janela são incluídos. Referências sem início usam
  somente a data de referência para inclusão, sem inventar início no nascimento.
- Vencido somente quando `expected_on < selected_day`, não no próprio limite.
- Observações por criança e marco, na data escolhida, com opção de desfazer.
- Visão histórica: observação posterior não conta como atingida no dia consultado;
  a data posterior é informada e o botão fica oculto para evitar sobrescrita acidental.
- Planejamento futuro é permitido; novas conquistas somente do nascimento até hoje.
- Fora do escopo: diagnóstico, idade corrigida, catálogo etário completo, inferência
  entre fontes, seleção de uma única referência e publicação em produção.

## Current behavior and sources

Consultados `.spec/README.md`, feature 030, arquitetura, templates, workspace,
permissões, componentes compartilhados e testes existentes. Esta é uma página
nova, sem migração de um fluxo clássico correspondente. Fontes e cobertura
editorial continuam na feature 030.

## Requirements

| ID    | Expected behavior                                                                  |
| ----- | ---------------------------------------------------------------------------------- |
| RF-01 | Selecionar criança e dia; recarregar ao alterar contexto, idioma ou atualizar.     |
| RF-02 | Mostrar sobreposição com três meses de calendário e preservar vencidos anteriores. |
| RF-03 | Vencidos não registrados aparecem primeiro, em vermelho e com rótulo textual.      |
| RF-04 | Gravar data de conquista por criança/código, com unicidade e operação idempotente. |
| RF-05 | Respeitar sessão, conta ativa, acesso vigente, permissões e CSRF nas mutações.     |
| RF-06 | Localizar interface, textos dos marcos, nomes de fontes e datas.                   |
| RF-07 | Tratar vazio, carregamento, falhas, histórico, futuro e acesso somente leitura.    |

## Acceptance criteria

- [x] CA-01: janela e prioridade verificadas com limites inclusivos, virada de ano e anos bissextos.
- [x] CA-02: observações persistidas, isoladas por criança e sem duplicatas.
- [x] CA-03: autenticação, autorização, CSRF e validação de datas exercitados.
- [x] CA-04: testes determinísticos isolam ORM, relógio e rede.
- [x] CA-05: pelo menos 95% de cobertura unitária do código entregue; evidências em tasks.md.
- [x] CA-06: página verificada no navegador, claro/escuro e desktop/mobile.
- [x] CA-07: build, typecheck e verificação de migrations passaram.

## Decisions and open questions

| Date       | Decision                         | Rationale / status                                                                                           |
| ---------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| 2026-11-30 | Usar meses do calendário         | Interpretação explicitada ao usuário; não uma janela de 90 dias.                                             |
| 2026-11-30 | Dia do acompanhamento            | Substitui “Data da observação” após dúvida do usuário; ajuda explica consulta e data salva.                  |
| 2026-11-30 | Idade cronológica                | Política de idade corrigida não definida para este catálogo.                                                 |
| 2026-11-30 | Meses fracionários interpolados  | Entre aniversários mensais, arredondando ao dia mais próximo; datas são projeções aproximadas da referência. |
| 2026-11-30 | Permissões próprias de conquista | Leitura requer também `core.view_child`; marcar requer add/change; desfazer requer delete.                   |

## Outcome

Implementação local entregue com catálogo, modelo e migration, serviço, API Ninja,
página e navegação. Validação feita em banco temporário com crianças fictícias.
Não houve deploy nem migration no banco familiar existente. A feature 030 continua
representando a primeira entrega documental; sua integração está registrada aqui.

Subsequent improvement: [Custom Developmental Milestones](../032-custom-developmental-milestones/spec.md)
adds a creation form and Seen before actions without changing the tracking date.
