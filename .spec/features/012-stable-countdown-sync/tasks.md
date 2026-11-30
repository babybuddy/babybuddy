# Tasks

- [x] Inspeção do estado de carregamento e referência de timers.
- [x] Preservação opt-in de conteúdo e prevenção de polls sobrepostos.
- [x] Regressões de resposta lenta, falha e mudança de identidade.
- [x] Testes/cobertura, typecheck e build Nuxt no Docker Jatobá.
- [ ] Imagem de distribuição e evidências.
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
