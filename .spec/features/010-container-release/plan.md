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
