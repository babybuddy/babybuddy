# 051 — Tasks

References: [specification](spec.md) and [technical plan](plan.md).

## Planning

- [x] Registrar solicitação e autorização limitada a planejamento.
- [x] Ler índice, regras, template e especificações relacionadas.
- [x] Inspecionar modelo Timer e contrato Ninja de início.
- [x] Documentar transições, arquitetura, critérios e questões pendentes.
- [x] Acrescentar extração simultânea opcional: outra mama, método passivo/ativo e volume em mL.
- [x] Consultar especificações 018/035 e regras existentes de lado e volume.
- [ ] Resolver dúvidas e inspecionar fluxos completos de web/Android.

## Implementation

- [ ] Aguardar solicitação de implementação.
- [ ] Comparar telas clássicas no navegador antes de alterar Nuxt.
- [ ] Implementar política, serviço, persistência e contratos compatíveis.
- [ ] Integrar clientes preservando rascunhos, ações e localização.
- [ ] Integrar extração opcional à amamentação, preservando coexistência, unidade mL, histórico e separação de ingestão.
- [ ] Definir vínculo e ciclo de vida da extração associada, incluindo alternância de mama e transição para sono.
- [ ] Adicionar testes unitários e medir cobertura mínima de 95% por escopo.
- [ ] Executar integrações e regressões separadas da cobertura unitária.
- [ ] Verificar telas, sincronização, histórico e estoque de fraldas.
- [ ] Atualizar documentação e status com resultados reais.

## Validation evidence

| Criterion         | Check / command                                   | Result                                                                   |
| ----------------- | ------------------------------------------------- | ------------------------------------------------------------------------ |
| Base inspecionada | `git branch --show-current`, `git rev-parse HEAD` | Referência registrada em spec.md; checkout com alterações preexistentes. |
| Planejamento      | Revisão dos três documentos e link no índice      | Escopo e pendências explícitos; nenhuma implementação.                   |
| Execução e visual | Não executadas nesta etapa                        | Pendente.                                                                |

### Unit coverage

- Código executável alterado: nenhum.
- Suíte, comandos concretos e escopo de produção: definir na implementação.
- Cobertura: não executada; mínimo futuro de 95% exclusivamente unitário.
- Integrações e regressões: não executadas.

## Completion

- [x] Registrar recurso como draft no índice.
- [ ] Implementar e validar critérios antes de marcar a feature como concluída.
