# 066 — Technical Plan

[Specification](spec.md) · [Tasks](tasks.md)

Adicionar task aos tipos aceitos pela API Ninja e pelo domínio. Reutilizar campos versionados e respostas JSON da feature 022, com até 20 tarefas e campos combinados. Validar booleanos no domínio e persistir false para tarefas ausentes. Manter permissões e transação da finalização. Sem nova migração.

No Nuxt, compartilhar a lista entre prévia e execução, separar tarefas das perguntas e restaurar o rascunho por realização. Confirmar persistência no histórico e isolamento entre ocorrências. Cobrir validação, renderização e interação com testes unitários e verificar integração Django separadamente.
