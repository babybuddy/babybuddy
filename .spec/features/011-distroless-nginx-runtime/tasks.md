# Tasks and Acceptance

## Implementação e validação — 29/11/2026

- [x] Inspecionar imagem LinuxServer 2.8.0 e configuração persistida sem alterar o volume original.
- [x] Restaurar Nginx no distroless; Nuxt/static servidos por Nginx, Django em 127.0.0.1:3000.
- [x] Reconhecer HTTPS apenas de peers TCP 10.0.0.0/8; preservar CSRF.
- [x] Migrar configuração padrão com backup; rejeitar customização desconhecida sem sobrescrever.
- [x] 21 testes unitários, 172/172 linhas (100%) dos módulos de runtime medidos em `.coveragerc.release`.
- [x] Build Docker no Jatobá com builder dedicado, 4 CPUs/6 GiB.
- [x] HTTP real: login HTTPS sem CSRF_TRUSTED_ORIGINS, rejeição de origem externa e token inválido.
- [x] Peer fora de 10/8 rejeitado mesmo forjando X-Forwarded-For=10.11.0.6.
- [x] Nuxt, estáticos, mídia, service worker e login clássico; assets/API inexistentes retornam 404.
- [x] Gunicorn inacessível pela rede Docker; processos executados com UID 911.
- [x] Ausência de shell, uv, pip, npm, Node, gcc, apt e dpkg; importação psycopg2/libpq aprovada.
- [x] Upgrade de fixture SQLite da 1.0.3: usuário, criança, chave, mídia e backup Nginx preservados.
- [x] PostgreSQL 17 isolado: migrations e sessão via Nginx aprovadas.
- [x] SIGTERM encerra com código 0; reinício preserva dados e login; término do Nginx encerra container com código 1.
- [x] Publicação GHCR 1.0.4 e teste HTTP da imagem baixada por digest.
- [ ] Implantação no servidor público e login no Android/navegador reais.

## Reprodução e evidências

Fontes remotos: `/home/jairomr/builds/babybuddy-proxy-fix` no Jatobá.
Todos os testes em Docker, sem escritas no backend da família. Containers HTTP
com 2 CPUs/2 GiB e clientes com 1 CPU/512 MiB. Redes isoladas 10.254.84.0/24
(confiável) e 172.30.84.0/24 (não confiável); nenhuma porta publicada.

Unidades no container `babybuddy-k3s-uv-check` (2 CPUs/3 GiB):
`uv sync --frozen`, `uv run coverage run --rcfile=.coveragerc.release -m unittest babybuddy.tests.test_container_unit babybuddy.tests.test_container_runtime_unit babybuddy.tests.test_container_nginx_unit`,
`uv run coverage report --rcfile=.coveragerc.release`.

Build: `docker buildx build --builder babybuddy-release-check --load --progress plain -f deploy/release/Dockerfile --target release --build-arg VERSION=1.0.4 -t ghcr.io/jairomr/babybuddy:1.0.4 .`.
Imagem local validada: `sha256:777fa2da19bd0a6e737c4e1c0549766dc4991cef9e3826aa8be28798657989a0`.
Nginx 1.26.3; base distroless fixada no Dockerfile. Este ID local não é digest de publicação.

Regressão HTTP: `deploy/release/tests/nginx_http_check.py trusted|untrusted`,
executada com `uv run --no-project python` em cliente Docker na respectiva rede.
Logs em `/home/jairomr/projetos/babybuddy-for-android/artifacts/nginx-*.log`.

Limites: fixture sintética, não cópia dos dados pessoais; PostgreSQL validado com
banco novo, não dump de produção. Leitura de mídia validada; upload de foto pelo
aparelho e peer IPv4 mapeado em IPv6 não exercitados. Falha real de Nginx e
supervisão unitária verificadas; não foi induzida falha de cada serviço em produção.
O destino de produção não foi identificado e não foi alterado.

## Publicação

Fonte: commit `928108c59c6ae0255abcdd5718941f1fe8f9b721`, tag `v1.0.4`.
[Container Release](https://github.com/jairomr/babybuddy/actions/runs/46326202676)
concluída com sucesso. Imagem `ghcr.io/jairomr/babybuddy:1.0.4`, digest OCI
`sha256:2a3615741a86a6ffd99315ccc26ed245913ae4cf3db9e3f31639b6eea4a952d8`.
Plataforma Linux amd64. Imagem baixada no Jatobá, revisão/versão OCI conferidas,
container recriado por digest com o mesmo volume sintético. Regressão HTTP de
login HTTPS, CSRF, API v1/v2, Nuxt, estáticos e mídia aprovada novamente.
Evidências: `nginx-published-pull.log`, `nginx-published-http.log` nos artefatos.
