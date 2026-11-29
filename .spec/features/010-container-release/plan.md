# Container Release — Plan

Infraestrutura em `deploy/release`, mantendo o target k3s existente. Novo target
`release` reutiliza frontend-build e backend. Configuração Django mantém variáveis
de banco existentes; SQLite padrão em /data. Entry point inicializa migrations,
cache e estáticos, então transfere o processo Python ao supervisor dos três processos.
Erros impedem o serviço de subir. Não há mudanças nas regras de negócio/API.

Publicação por tag Git via Actions e GITHUB_TOKEN temporário, sem PAT em arquivo.
Testar unidade com subprocess/exec mocks, >=95% por módulo, configuração sem
exclusões de settings. Smoke separado com volume vazio, persistência após restart,
respostas HTTP e processo worker. Não usar dados reais no smoke.

## 1.0.1 correction

Release now uses the independent `deploy/release/Dockerfile`, with Python venv
and Node build stages and no uv. Repository validation still uses uv. Runtime
invokes installed Python/Gunicorn directly; migrations retain fail-fast behavior.

## Production PostgreSQL — 1.0.2

Production settings require a PostgreSQL engine and never fall back to SQLite.
`psycopg2` is compiled in the dependencies stage using gcc and libpq-dev. Only
libpq5 is installed in the final release stage; no compiler, uv or Node runtime.
Nginx is retained as explicitly confirmed by the user. DATABASE_URL configures
the external database; /data remains for media/static files. Test migrations and
restart against an isolated real PostgreSQL instance before publishing.
