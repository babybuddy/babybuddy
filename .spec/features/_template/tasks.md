# NNN — Tarefas

Referências: [especificação](spec.md) e [plano técnico](plan.md).

Substituir os itens abaixo por tarefas concretas conforme o escopo da feature.

## Planejamento

- [ ] Definir requisitos e critérios de aceite.
- [ ] Conferir o código afetado e registrar a solução técnica.
- [ ] Conferir nomes em inglês, padrões Django e separação de responsabilidades.
- [ ] Resolver as dúvidas que impedem a implementação.

## Implementação

- [ ] Implementar as mudanças descritas no plano.
- [ ] Criar testes unitários para todo comportamento novo ou alterado, isolando
      dependências com mocks ou fakes sem substituir a unidade testada.
- [ ] Executar os testes via `uv run` e verificar cobertura unitária de linhas
      mínima de 95% do código de produção novo ou alterado.
- [ ] Validar os critérios de aceite e as regressões pertinentes.
- [ ] Atualizar a documentação afetada.

## Evidências de validação

| Critério | Verificação / comando | Resultado |
| --- | --- | --- |
| CA-01 | Preencher | Não executado |

### Cobertura unitária

- Código medido (arquivos e linhas novos ou alterados): preencher.
- Suíte unitária e dependências mockadas: preencher.
- Comando via `uv run`: preencher.
- Relatório e cobertura obtida: não executado; mínimo exigido de 95%.
- Verificações de integração e regressão, registradas separadamente: preencher.

## Encerramento

- [ ] Registrar resultado e limitações em `spec.md`.
- [ ] Confirmar testes passando e evidência de cobertura unitária mínima de 95%.
- [ ] Atualizar o estado da feature no índice e na especificação.

Marcar a feature como concluída somente quando os critérios aplicáveis tiverem
sido atendidos. Registrar impedimentos e verificações não executadas explicitamente.
