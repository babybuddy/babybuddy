# Container Release — Tasks

- [x] Imagem única e inicialização com migrations, cache e estáticos.
- [x] Configuração para volume persistente e PostgreSQL via DATABASE_URL.
- [x] Documentação de execução, proxy, primeira conta e backup.
- [x] Workflow por tag v*.*.* para GHCR.
- [x] Unitários: quatro testes, 24/24 linhas (100%) em babybuddy.container e
      babybuddy.settings.container, sem excluir settings.
- [x] Smoke de imagem e reinício com volume persistente.
- [ ] Commit/push da branch e tag v1.0.0.
- [ ] Publicação GHCR verificada.

```sh
uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.release -m unittest babybuddy.tests.test_container_unit
uv run --no-project --with coverage coverage report --rcfile=.coveragerc.release
```

Integração não entra na cobertura unitária. Build executado no Docker remoto do
Jatobá usando target release; commands Python/npm da imagem passam por uv run.

Smoke Linux amd64 no Docker remoto: banco SQLite vazio recebeu migrations de
careplans/countdowns/notifications; raiz Nuxt, service worker e API retornaram
HTTP 200. Após restart, HTTP 200, migration countdowns única e arquivo de mídia
preservado. Nginx, Gunicorn e worker supervisionados ativos. Dados sintéticos
em volume exclusivo `babybuddy-release-smoke`; produção/teste existente intactos.
