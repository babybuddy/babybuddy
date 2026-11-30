# Tasks

- [x] Inspeção do estado de carregamento e referência de timers.
- [x] Preservação opt-in de conteúdo e prevenção de polls sobrepostos.
- [x] Regressões de resposta lenta, falha e mudança de identidade.
- [x] Testes/cobertura, typecheck e build Nuxt no Docker Jatobá.
- [x] Imagem de distribuição e evidências.
- [ ] Conferência no servidor público após atualização.

## Validação em 30/11/2026

82 testes aprovados; cobertura de linhas global 99,28%. Build Nuxt e typecheck
aprovados no target `frontend-check` de `deploy/k3s/Dockerfile`, com uv 0.9.11,
Node 24 e builder `babybuddy-release-check` (4 CPUs/6 GiB) no Jatobá.
Fontes isolados em `~/builds/babybuddy-countdown-refresh`. Log local Android:
`artifacts/countdown-web-check.log`. Teste verifica identidade do elemento DOM
antes/durante/depois de resposta lenta e ausência de consultas sobrepostas.
Runtime Nginx/distroless e API não alterados; versão de distribuição 1.0.6.
Não foi realizada inspeção visual manual nem atualização do servidor público.

Revisão final: alerta de falha de atualização fica dentro de care-content,
sem ocupar uma coluna adicional do grid. Regressão de falha/retry aprovada;
1.0.6 é a versão indicada, sucedendo a publicação intermediária 1.0.5.

## Publicação

Fonte `50758427a5842ca1bcde36615a3453690449f2d2`, tag `v1.0.6`.
[Release](https://github.com/jairomr/babybuddy/actions/runs/46362780181) concluída
com sucesso. `ghcr.io/jairomr/babybuddy:1.0.6` (Linux amd64), digest OCI
`sha256:f210b08dff1fd6f9ecf279c666d080c4f3b7d96534c61f5ba0d2913f29ee60c3`.
Manifesto consultado diretamente no GHCR. Cobertura de linhas dos arquivos
alterados: CountdownWorkspace 96,9%, WorkspaceShell 96,66%, useResource 100%.
A instalação pública não foi atualizada nesta entrega.
