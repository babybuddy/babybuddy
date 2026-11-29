# 001 — Ninja API Foundation

- Estado: concluída
- Criada em: 2026-11-29
- Atualizada em: 2026-11-29
- Prioridade: não definida
- Base: `master`, commit `1638cfb02e2681c5a0c2f24fdf8d20048fda995a`.

Documentos: [plano](plan.md) e [tarefas](tasks.md).

## Objetivo e escopo

Adotar Django Ninja para todo novo endpoint e reservar um prefixo independente
da API DRF existente. Criar a base da API com um endpoint de liveness, documentação
e schema próprios, preservando as rotas e os contratos dos clientes atuais.

Esta entrega não migra os endpoints de negócio existentes nem implementa uma nova
autenticação por token. A migração completa do fluxo Pipenv para um projeto uv
também permanece fora desta entrega; a execução usa uv com as dependências atuais.

## Requisitos

- RF-01: novos endpoints usam Ninja sob `/api/v2/`, namespace `api-v2`.
- RF-02: `/api/`, `/api/children/` e os demais endpoints DRF mantêm seus contratos.
- RF-03: `GET /api/v2/health/` retorna HTTP 200 e exatamente `{"status": "ok"}`,
  sem autenticação, acesso a banco ou serviços externos. Escritas retornam 405.
- RF-04: docs e OpenAPI ficam em `/api/v2/docs` e `/api/v2/openapi.json`.
- RF-05: operações futuras herdam autenticação de sessão; cada feature define
  permissões explicitamente. A exceção pública de health é explícita.
- RF-06: testes unitários isolados atingem pelo menos 95% de cobertura do código
  de produção novo ou alterado. Verificações de roteamento são medidas separadamente.

## Critérios de aceite

- [x] Health responde com o contrato acima e rejeita métodos de escrita.
- [x] Namespace, prefixo, docs e schema são independentes da API legada.
- [x] Resolução das rotas legadas e suíte de regressão aplicável passam.
- [x] Testes unitários passam e cobertura mínima de 95% está comprovada via uv.
- [x] Convenção Ninja está registrada no `AGENTS.md` e na documentação.

## Decisões

- Usar `/api/v2/` antes da inclusão das rotas legadas no URLconf compartilhado.
- Health é apenas liveness, sem diagnóstico de banco ou exposição de dados.
- Nenhuma camada de domínio artificial será criada para uma resposta estática.
  Futuras regras de negócio ficam fora dos handlers HTTP.
- Docs e schema públicos contêm somente o contrato desta API.

## Resultado

API Ninja implementada em `/api/v2/`, com endpoint de liveness, docs e schema
independentes. Validação: 585 testes passaram, sendo 13 novos, 571 de regressão e
1 legado isolado. A cobertura exclusivamente unitária do escopo desta feature
atingiu 100%. Comandos e limites estão em `tasks.md`; nenhum deploy foi realizado.
