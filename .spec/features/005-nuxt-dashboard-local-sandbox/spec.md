# 005 — Nuxt Dashboard and Local Sandbox

- Estado: concluída.
- Criada em: 2026-11-29.
- Escopo autorizado: implementar frontend Nuxt Shadcn Dashboard e copiar os dados
  da VM para testes locais em SQLite, preservando produção.

Documentos: [plano](plan.md) e [tarefas](tasks.md).

## Resultado esperado

Dashboard Nuxt com componentes shadcn-vue, sessão Django, tradução pt-BR,
seleção de criança, resumo, histórico pesquisável e consulta de medicação.
Os dados vêm exclusivamente do backend local com SQLite. A interface clássica
permanece disponível para cadastrar/editar os tipos existentes durante a migração.
Tratamentos, calendário de doses e contagens regressivas continuam especificados
nas features 002/003/004; esta entrega não os apresenta como implementados.

## Requisitos

- RF-01: copiar todas as coleções disponíveis na API da VM e suas mídias usando
  somente GET, sem transportar usuários, senhas, tokens, webhooks ou configurações.
- RF-02: guardar snapshot bruto, mídia e evidência de validação em diretório local
  ignorado pelo Git; não sobrescrever dados existentes durante a importação.
- RF-03: usar configurações locais explícitas para SQLite, cache, mídia e notificações;
  variáveis de produção não podem redirecionar escrita para outro banco ou storage.
- RF-04: frontend baseado em Nuxt Shadcn Dashboard, responsivo e com dados reais;
  estados de login, carregamento, erro e vazio precisam funcionar.
- RF-05: nova API em Ninja, com sessão Django, CSRF, autorização e acesso expirado.
- RF-06: preservar os contratos DRF e todas as alterações preexistentes do checkout.
- RF-07: entregar testes unitários com cobertura mínima de 95% Python/JS separada,
  integrações pertinentes, build e inspeção visual local.

## Critérios de aceite

- [x] Snapshot atual da VM e foto preservados, com contagens/conteúdos conferidos.
- [x] Importação local protegida contra destino não SQLite e banco já preenchido.
- [x] Login local, filtro de criança, resumo e histórico funcionam no Nuxt.
- [x] Nenhum código de frontend conhece o token ou o endereço de produção.
- [x] Testes, cobertura, build, evidências e comandos registrados em tasks.md.

## Referência visual

[Nuxt Shadcn Dashboard](https://nuxt.com/templates/nuxt-shadcn-dashboard),
[fonte MIT](https://github.com/dianprata/nuxt-shadcn-dashboard). Aproveitar configuração
e componentes necessários, retirando demos e serviços de hospedagem alheios ao projeto.
