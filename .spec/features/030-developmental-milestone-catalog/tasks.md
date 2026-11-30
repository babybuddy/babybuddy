# 030 — Tasks

References: [specification](spec.md), [technical plan](plan.md), [catalog](catalog.md).

## Planning

- [x] Consultar convenções, template, índice e mecanismo gettext existente.
- [x] Delimitar entrega documental e cobertura de cada fonte.
- [x] Preservar alterações preexistentes no checkout.

## Implementation

- [x] Pesquisar cinco instituições em fontes oficiais.
- [x] Conferir PDF brasileiro: página impressa 81 / página PDF 83 em imagem.
- [x] Conferir também página impressa 82 / PDF 84 para distinguir a continuação; não incluída nesta edição do catálogo.
- [x] Registrar 58 linhas com inglês e proposta de tradução pt-BR.
- [x] Documentar versões, localizadores e tipos de referência etária.
- [x] Explicitar contrato gettext e limitações de extração de strings dinâmicas.
- [x] Validar documentos e atualizar índice.

## Validation evidence

Consulta de fontes em 2026-11-30. PDF extraído com `pdftotext -layout`;
imagens geradas com `pdftoppm -f 83 -l 84 -scale-to 1800 -png` e inspecionadas.
O PDF e as imagens são temporários, não fazem parte da entrega.

| Criterion | Check / command                                                                                   | Result                                                            |
| --------- | ------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| CA-01     | `uv run python` com verificação de linhas Markdown e códigos                                      | 58 registros, códigos únicos, cinco células preenchidas por linha |
| CA-02     | Consulta dos links oficiais e leitura das seções citadas                                          | Sete referências documentais de cinco instituições                |
| CA-03     | Verificação de limites e inspeção das faixas coloridas                                            | 16 faixas BR e seis janelas OMS conferidas                        |
| CA-04     | Leitura do contrato e de `dashboard/workspace/i18n.py`                                            | Inglês = msgid; pt-BR = msgstr; código separado                   |
| CA-05     | Revisão do escopo e cobertura                                                                     | Catálogo inicial; integração não entregue                         |
| CA-06     | `git diff --check -- .spec/features/README.md .spec/features/030-developmental-milestone-catalog` | Sem erros                                                         |

### Unit coverage

Não aplicável: somente documentação; nenhum comportamento executável alterado.
Não foram executados testes da aplicação nem verificação de interface.

## Completion

- [x] Registrar resultado e limites em spec.md.
- [x] Registrar validação documental.
- [x] Atualizar status documental no índice.

A integração no aplicativo, revisão editorial de publicação e expansão para
outras faixas etárias são etapas futuras, não tarefas concluídas desta entrega.
