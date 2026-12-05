# 032 — Custom Developmental Milestones

- Status: completed locally
- Created: 2026-11-30
- Updated: 2026-11-30
- Priority: user requested
- Code reference: `master`, `344d70e60645c6512cdda290f2365865c2f88897`; alterações anteriores preservadas.

Related documents: [technical plan](plan.md), [tasks](tasks.md), [tracking](../031-developmental-milestone-tracking/spec.md).

## Problem and objective

Permitir cadastrar novos marcos pela página de acompanhamento e registrar que uma
habilidade já tinha sido observada antes, tanto durante o cadastro quanto nos
marcos existentes. O usuário pediu “Visto antes”, por analogia ao registro anterior
de medicação; nenhum fluxo de medicação é alterado nesta entrega.

## Scope

- Botão Novo marco abre `#/milestones/new`.
- Campos: nome, descrição opcional, idade inicial/final em meses, nome/link de fonte opcionais.
- Marcos personalizados pertencem ao catálogo compartilhado da instância; observações continuam separadas por criança.
- Textos cadastrados são conteúdo do usuário, preservados como digitados; interface e fontes institucionais usam gettext.
- Idades entre 0 e 216 meses, uma casa decimal, início menor ou igual ao fim.
- Fonte sem link aparece como texto; fallback traduzido “Marco personalizado”.
- Visto antes no cadastro: data obrigatória e criança selecionada; criação e observação atômicas.
- Visto antes na lista: informar data anterior sem alterar o dia usado para consultar os marcos.
- Não inclui edição/exclusão do catálogo personalizado nem ampliação do catálogo institucional.

## Current behavior and sources

Feature 031 já fornece janela, estados, observações e permissões. DataForm,
ToggleChoice, useResource e useMutation foram consultados/reutilizados. A nova
tela não migra uma contraparte clássica; a referência a medicação descreve a
intenção do usuário, não altera o formulário de medicamento.

## Requirements

| ID    | Expected behavior                                                                             |
| ----- | --------------------------------------------------------------------------------------------- |
| RF-01 | Abrir cadastro acessível por capability de criação.                                           |
| RF-02 | Validar nome, idades, comprimentos e URL HTTP(S) com Django ModelForm/model.                  |
| RF-03 | Incluir marco criado na mesma projeção de janela/vencidos da feature 031.                     |
| RF-04 | Criar observação anterior somente para a criança selecionada e com permissão.                 |
| RF-05 | Erro de observação não deixa definição incompleta no banco.                                   |
| RF-06 | Permitir informar observação anterior em marcos existentes sem mudar o dia do acompanhamento. |
| RF-07 | Sessão, CSRF, conta ativa, traduções, loading, erros e readonly preservados.                  |

## Acceptance criteria

- [x] Cadastro exibe campos e salva referência reutilizável.
- [x] Faixas invertidas, fora dos limites e URL inválida são recusadas; constraint de banco protege a faixa.
- [x] Nome/descrição do usuário aparecem escapados na interface, sem avaliação como HTML.
- [x] Observação anterior exige criança, data válida e permissões; rollback de falha exercitado.
- [x] Novo marco participa da janela, estado atingido e prioridade de vencidos.
- [x] Testes unitários passam com >=95% de linhas, separados da integração.
- [x] Navegador, typecheck, build e migrations verificados conforme tasks.md.

## Decisions and open questions

| Date       | Decision                       | Rationale / status                                                              |
| ---------- | ------------------------------ | ------------------------------------------------------------------------------- |
| 2026-11-30 | Nome e descrição livres        | São dados do usuário; não traduzir automaticamente seu conteúdo.                |
| 2026-11-30 | Fonte opcional                 | Permite registrar observações familiares sem inventar referência institucional. |
| 2026-11-30 | Visto antes em ambos os fluxos | Evita mudar a data de consulta apenas para registrar algo já observado.         |
| 2026-11-30 | Criação sem edição/exclusão    | Limite do pedido atual.                                                         |

## Outcome

Cadastro e observações anteriores implementados e verificados em banco temporário.
Nenhum deploy ou migration no banco familiar. O catálogo institucional permanece
parcial: a janela de crianças menores pode conter somente itens brasileiros.
