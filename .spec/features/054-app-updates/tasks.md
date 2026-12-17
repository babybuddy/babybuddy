# App Updates — Tasks

- [x] Inspecionar instruções, integração e distribuição existentes.
- [x] Implementar modelo/migração, serviços, API Ninja e tela administrativa.
- [x] Integrar consulta, download e instalação Android (feature 048).
- [x] Validar unidades, cobertura, migração, permissões e contrato com APK real.
- [x] Compilar frontend, verificar tipos e catálogo pt-BR.
- [ ] Inspecionar visualmente as telas conectadas em claro/escuro.
- [ ] Implantar backend/frontend no destino de uso.
- [ ] Validar atualização instalada no aparelho físico.

## Validation — 2026-12-04

Base local: `master`, `0c97b0566adf81bdcf63b3abe40a0cb8c0570930`, mais
as alterações desta feature. Não houve commit, push ou implantação.

Docker no Jatobá: diretório exclusivo
`~/builds/babybuddy-for-android/app-updates-20261204/backend`.
Imagem `babybuddy-update-validation:20261204`,
`sha256:5960b5307497b63faf1672be8f01457cbc0d1529d7c8acd05510dc9d8de86a8a`,
container limitado a quatro CPUs e 8 GiB. Dockerfile de validação em
`../babybuddy-for-android/tools/app-updates/Dockerfile`.

- `uv sync --frozen`: aprovado, Androguard 4.1.4 fixado no lockfile.
- Unidade: oito testes; **173/173 linhas, 100%** nos módulos
  `babybuddy.app_releases`, `babybuddy.app_release_models`,
  `babybuddy.app_release_messages`, `api_v2.app_releases`.
- Comando: `uv run coverage run --rcfile=/dev/null --source=babybuddy.app_releases,babybuddy.app_release_models,babybuddy.app_release_messages,api_v2.app_releases -m django test babybuddy.tests.test_app_releases_unit --settings=babybuddy.settings.test --noinput`.
- Integração/regressão: oito testes aprovados em SQLite isolado, incluindo
  upload/publicação/download de APK 3.2.0+38 real, hash e tamanho iguais,
  autenticação, staff, CSRF, retirada, versões e contrato OpenAPI.
  `APK_TEST_PATH=/workspace/final.apk DATABASE_URL=sqlite:////tmp/app-updates.sqlite3 uv run python manage.py test babybuddy.tests.test_app_releases_integration api_v2.tests.test_routing --settings=babybuddy.settings.test --noinput`.
  Arquivos de integração usam storage temporário; nenhum banco da família usado.
- Migração aplicada na base de teste; `makemigrations --check --dry-run`
  aprovado. Concorrência PostgreSQL não foi exercitada nesta execução.
- Frontend: **250 testes / 42 arquivos aprovados**, `uv run npm run typecheck`
  e `uv run npm run build` aprovados.
- Cobertura web: **98,55% das linhas**, incluindo AppUpdates (100%),
  WorkspaceShell (96,66%) e WorkspaceSidebar (100%). Comando:
  `uv run npm run test:coverage -- --coverage.include='app/components/workspace/{AppUpdates,WorkspaceShell,WorkspaceSidebar}.vue'`.
- Black e diff revisados. Catálogo pt-BR compilado via Babel e traduções novas
  verificadas em Django. O checker geral de placeholders do Babel apontou oito
  inconsistências preexistentes no catálogo; elas não foram alteradas nesta feature.

Relatórios de unidade/cobertura e integração em `evidence/`. APK, assinatura e
comandos Android estão na feature 048 do projeto irmão.

## Inspection limits

CUA retornou `apps: []` e `browsers: []`. ADB sem dispositivos; Jatobá sem KVM.
Não há evidência visual de navegador/app conectado nem instalação no aparelho.
Builds, widgets e Robolectric não substituem essas verificações. A implementação
está entregue nos fontes; implantação e validação visual permanecem pendentes.

## Publication preparation — 2026-12-04

Usuário autorizou publicar a API e enviar o APK à plataforma. Versão do servidor:
3.2.0. Checkout confirmado alinhado com origin/master antes da publicação.

A suíte completa executou **1.151 testes, OK, quatro ignorados**, em Docker no
Jatobá (`DATABASE_URL=sqlite:///:memory: uv run python manage.py test --settings=babybuddy.settings.test --noinput`).
Foram repostos os CSVs versionados de reports/data omitidos pela sincronização
inicial. O teste de cobertura dos webhooks foi ajustado para excluir explicitamente
as cinco tabelas de configuração/estoque/projeção de fraldas, que não são registros
de cuidados; o contrato e a lista de webhooks de produção não foram modificados.
O problema já existia em HEAD, após a feature de estoque.

`uv run npm exec -- gulp lint` executado no Docker/Jatobá. O hook local não deve
reexecutar formatadores/testes nesta máquina; o commit usa a validação remota.
APK de publicação: 3.2.0+38, SHA256
`20b22fe33fc9fa0d6ca59c68b56735453a9d26a7aef7498b50ce8e955d7cfe25`.
Acesso administrativo para upload foi solicitado, pois não há navegador conectado
nem acesso SSH de produção confirmado nesta sessão.

### Signing certificate change (3.8.2)

Jatobá Podman, apkcert.ppQGDG, localhost/bb-api-check:066, uv sync --frozen
--no-install-project. Ran uv run --no-sync coverage run --source=babybuddy.app_releases
manage.py test babybuddy.tests.test_app_releases_unit (8 passed, 82/82 lines)
and uv run --no-sync manage.py test babybuddy.tests.test_app_releases_integration
(3 passed with APK_TEST_PATH pointing to 3.7.11+64). Confirmed certificate
separation, rollback rejection and real APK upload/download integrity.
