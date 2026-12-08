# 042 — Tasks

References: [specification](spec.md) and [technical plan](plan.md).

## Delivery

- [x] Confirmar múltiplas conexões, cópia e QR; incorporar orientação posterior
      de criar uma experiência nova sem painel da chave compartilhada.
- [x] Inspecionar código, contrato do QR e tela clássica antes de alterar Nuxt.
- [x] Modelo próprio, migração aditiva, serviços transacionais e hash do token.
- [x] Router Ninja com sessão/CSRF e autenticação das novas credenciais.
- [x] Tela nova: criar, listar, copiar, QR, ocultar, renomear, substituir, revogar.
- [x] Traduções pt-BR, datas no idioma/fuso ativo e estados claro/escuro.
- [x] Testes unitários, cobertura, integração e upgrade SQLite/PostgreSQL.
- [x] Regressões de API/frontend, typecheck, build e documentação.

## Validation evidence — 2026-12-01

Código base `feature/release-3.0.0`, `edcc091ede4f989e31bb47a723848c0c66adcf53`.
As alterações preexistentes da feature 041 e do importador local foram preservadas.
Testes iniciais locais com Python 3.14; validação final também em Docker Jatobá,
contexto `jatoba-docker`, imagem `babybuddy-skip-frontend:20261201` (Python 3.12,
Node 24), container exclusivo `babybuddy-connected-validation`. PostgreSQL 18
isolado em rede exclusiva, sem portas publicadas e sem dados reais.

### Unit coverage

```sh
uv run coverage run --rcfile=.coveragerc.unit --source=babybuddy.connected_apps,babybuddy.connected_app_models,babybuddy.migrations.0040_connectedapp,api.authentication,api_v2.connected_apps,dashboard.workspace.i18n manage.py test babybuddy.tests.test_connected_apps_unit --settings=babybuddy.settings.test --noinput
uv run coverage report --rcfile=.coveragerc.unit
uv run npm --prefix frontend run test:coverage -- connected-apps.test.ts workspace.test.ts --coverage.include=app/components/workspace/CredentialPanel.vue
```

- Python: **12 testes aprovados, 100% de 171 linhas** no escopo acima em Python
  3.12. Arquivos não executados incluídos via source explícito. ORM, relógio e
  aleatoriedade isolados; código real de hash/QR, validação e projeção exercitado.
- Frontend: **23 testes aprovados; 100% de 61 linhas** do painel novo (98,75% de
  statements e 93,33% de branches). Transporte e clipboard simulados. Inclui
  criação, renomeação, confirmação/cancelamento, substituição, revogação, erro,
  retry, segredo descartado, cópia bem-sucedida e falha de clipboard.
- Suite workspace cobre a montagem do painel com idioma/fuso fornecidos pelo shell.
- Integração e browser não foram usados para atingir a cobertura unitária.
- `.coveragerc.unit` ampliada; não se afirma cobertura global de 95% do repositório.
- Relatório local: `data/connected-apps-validation/backend-coverage.json`.

### Integration and regressions

```sh
uv run manage.py test api_v2.tests babybuddy.tests.tests_access_expiry babybuddy.tests.tests_caregiver babybuddy.tests.test_connected_apps_upgrade --settings=babybuddy.settings.test --noinput
uv run manage.py test api_v2.tests.test_connected_apps_integration babybuddy.tests.test_connected_apps_upgrade --settings=babybuddy.settings.test --noinput
uv run manage.py makemigrations babybuddy --check --dry-run --settings=babybuddy.settings.test
uv run npm --prefix frontend test
uv run npm --prefix frontend run typecheck
uv run npm --prefix frontend run build
```

- SQLite: **229 testes aprovados** na regressão ampliada da API. Upgrade adicional
  local passou; preserva usuário/token já existentes ao aplicar a migração 0040.
- PostgreSQL 18: **7 testes aprovados** de integração/upgrade com DATABASE_URL
  apontando exclusivamente para o banco descartável.
- Testes verificam acesso cruzado, CSRF, validação, conta inativa/expirada,
  token inválido/revogado/substituído, independência das conexões, permissões da
  API, ausência de segredo/hash na listagem e intervalo de cinco minutos do uso.
- Migrações: `No changes detected in app 'babybuddy'`.
- Frontend completo: **225 testes em 37 arquivos aprovados**. Typecheck e build
  de produção aprovados com Node 24. Avisos preexistentes em stubs Vue e opção
  `css.devSourcemap` não impediram os checks.
- Uma primeira cópia para Docker omitiu `reports/data` ao excluir diretórios de
  dados. Restaurados os CSVs versionados e repetida a regressão: 229 aprovados.
  Não houve alteração de código de relatórios.
- Catálogo pt-BR compilado; teste unitário confirma rótulos e interpolação.
- Black e `git diff --check` aprovados.

### QR validation

- Parser Kotlin inspecionado em
  `../babybuddy-for-android/app/src/main/java/eu/pkgsoftware/babybuddywidgets/login/LoginData.kt`:
  prefixo `BABYBUDDY-LOGIN:`, campos `url`, `api_key`, `session_cookies`.
- QR SVG real produzido por `pairing` rasterizado e decodificado com ZXing;
  payload decodificado igual ao original, incluindo subdiretório e ingresso.
- Comando: `PYTHONPATH=$PWD uv run --with zxing-cpp --with cairosvg python
data/connected-apps-validation/verify_qr.py` — aprovado. Dependências temporárias,
  sem alteração do lockfile. Não foi testada câmera de aparelho físico.

### Browser inspection

- Clássico antes da mudança: `/user/add-device/` no fixture 8021, chave,
  regeneração e QR juntos. Estáticos dessa prévia clássica não carregaram;
  estrutura, controles e QR foram vistos, sem alegar fidelidade do CSS clássico.
- Nova interface em cópia descartável do fixture, backend 8022/frontend 3022,
  usuário de teste `connected-preview`, somente dados fictícios.
- Desktop claro: lista vazia, campo de nome, botão desabilitado, criação,
  token/QR e confirmação de cópia bem-sucedida.
- Mobile 390×844 claro: pareamento, copiar/ocultar, QR e lista com datas.
- Mobile escuro: QR com fundo branco legível, ações com quebra de linha,
  confirmações de substituição/revogação e cancelamento, sem confirmação digitada.
- Desktop escuro: lista e ações. Conexão revogada e último uso vistos após recarga;
  estado revogado não oferece substituir/revogar novamente.
- Tema salvo persistiu após recarga. Restaurados sistema e viewport ao terminar.
- Backend temporário encerrou durante uma recarga: tela apresentou erro/retry;
  após reinício do mesmo fixture, retry recuperou a tela e a sessão.
- Substituição/revogação efetivas verificadas por testes de componente e HTTP;
  no browser foram inspecionadas as confirmações e seu cancelamento.
- Não houve alteração de tokens globais nem auditoria de todas as outras telas.

## Completion and limits

Implementação concluída e validada em ambiente de desenvolvimento. Sem commit,
push, publicação, implantação ou alteração no banco da família. O aplicativo
móvel não foi modificado; uso por câmera em aparelho físico permanece uma
validação externa não realizada. As novas credenciais acessam a API de dados
atual; esta entrega não habilita tokens indiscriminadamente nos endpoints v2.
