# Container Release

- Estado: correção 1.0.3 validada localmente; publicação pendente.
- Criada em: 2026-11-29.

Publicar commits e imagem `ghcr.io/jairomr/babybuddy:1.0.0`, com migrations na
inicialização. Imagem única reúne interface Nuxt, Django e worker dos timers.
Banco e mídia persistem fora da imagem. Não implantar em produção nesta entrega.

Aceite: testes de inicialização/falha, smoke de imagem com banco vazio e reinício,
push Git e tag v1.0.0, publicação GHCR confirmada. Sem credenciais embutidas.

Current release 1.0.2 requires PostgreSQL and uses source-built psycopg2 linked
to system libpq. Nginx retained; no uv, Node or compiler in the runtime image.

## Correção em implementação — 1.0.3

Substitui os requisitos anteriores de Nginx e PostgreSQL obrigatório. Runtime
obrigatoriamente distroless, com uv permitido somente no build. Preservar o banco
existente, seja SQLite ou PostgreSQL, /config, /app/www/public, chave e mídia.
Sem herdar a imagem LinuxServer. Inicialização e serviços executados em Python.
