# 016 — Tasks

References: [specification](spec.md) and [technical plan](plan.md).

## Implementation

- [x] Conferir PR `1396a410` e checkout `e70685fd`; preservar diagnóstico de deploy local.
- [x] Preparar dependências com `uv sync --frozen` e `uv run npm ci`.
- [x] Corrigir formatação Black/Prettier sem mudança de comportamento.
- [x] Excluir artefatos gerados e dados locais dos linters.
- [x] Atualizar expectativas exatas de permissões, rotas OpenAPI e modelos de webhooks.
- [x] Registrar migrações pendentes de metadados já definidos nos modelos.
- [x] Concluir regressão completa após correções.

## Environment and commands

Python 3.14.3, Node 24.22.3, npm 11.21.3. Node/npm foram instalados somente em
`/tmp/babybuddy-pr1202-tools`, sem alteração da instalação global. Para reproduzir
nesta máquina, prefixar comandos Node com
`PATH=/tmp/babybuddy-pr1202-tools/node_modules/.bin:$PATH`.

Todos os comandos Django usam `DATABASE_URL=sqlite:///:memory:` e
`--settings=babybuddy.settings.test`. Nenhum banco real foi migrado.

| Check            | Command                                                                                                                              | Result                                                              |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------- |
| Lint             | `uv run npx gulp lint`                                                                                                               | Passou após Black, Prettier e exclusão de artefatos                 |
| Permissões       | `uv run python manage.py test core.tests.tests_apps --settings=babybuddy.settings.test --noinput`                                    | 9 testes passaram                                                   |
| Comandos e rotas | `uv run python manage.py test babybuddy.tests.tests_commands api_v2.tests.test_routing --settings=babybuddy.settings.test --noinput` | 12 testes passaram                                                  |
| Migrações        | `uv run python manage.py makemigrations --check --dry-run --settings=babybuddy.settings.test`                                        | No changes detected                                                 |
| Frontend         | `uv run npm --prefix frontend run test:coverage`                                                                                     | 12 arquivos, 90 testes passaram; 99,32% de linhas (1333/1342)       |
| Tipos            | `uv run npm --prefix frontend run typecheck`                                                                                         | Passou com Node 24                                                  |
| Build            | `uv run npm --prefix frontend run build`                                                                                             | Passou; aviso existente de depreciação de `css.devSourcemap`        |
| Regressão CI     | `uv run npx gulp coverage`                                                                                                           | Passou: 742 testes + 1 teste isolado; cobertura consolidada; exit 0 |

## Unit coverage

- `uv run coverage run --rcfile=.coveragerc.unit manage.py test --pattern='test*unit.py' --settings=babybuddy.settings.test --noinput`, seguido de `uv run coverage report --rcfile=.coveragerc.unit`: **128 testes**, **1776/1777 linhas (99,94%)** no escopo configurado. A linha não coberta é `notifications/services.py:52`.
- Container: `uv run coverage run --rcfile=.coveragerc.release manage.py test babybuddy.tests.test_container_unit babybuddy.tests.test_container_runtime_unit babybuddy.tests.test_container_nginx_unit --settings=babybuddy.settings.test`, seguido do report correspondente: **21 testes, 172/172 linhas (100%)**.
- Deploy: `uv run coverage run --rcfile=.coveragerc.deploy manage.py test babybuddy.tests.test_release_deploy_unit --settings=babybuddy.settings.test`, seguido do report correspondente: **5 testes, 41/41 linhas (100%)**.
- Essas medições são separadas da integração. Não representam cobertura unitária de todo o legado.
- Não houve nova lógica de produção: os cinco arquivos Python de produção formatados mantiveram AST idêntica ao HEAD. Mudanças adicionais são testes, configuração de lint, documentação e migrações de metadados; não exigem testes unitários artificiais.

## Initial failures and limitations

- Node 20/npm 9 e Gulp ausente impediam a primeira reprodução local; resolvido com as versões requeridas e dependências do lock.
- Forçar `--parallel=4` no Python 3.14 falhou por `forkserver`; o `--parallel` automático do CI escolhe um processo suportado.
- Cinco falhas de asserção eram expectativas antigas: três de permissões, uma do OpenAPI e uma de classificação dos modelos para webhooks.
- Execuções iniciadas antes da criação das migrações ficaram inválidas quando testes chamaram `migrate` dentro de transações; substituídas por uma execução iniciada depois das alterações.
- A validação inicial usou somente Python 3.14. A ampliação para a matriz completa está registrada abaixo. PostgreSQL não foi executado.
- Não houve mudança visual intencional; não foi feita inspeção de navegador.
- A validação foi concluída antes da publicação; o usuário autorizou posteriormente commit e push para a master do fork, atualizando a PR 1202. Nenhum deploy manual foi solicitado.

## Completion

- Validação concluída em 2026-11-30: 743 testes Django passaram, incluindo recuperação de senha isolada.
- Os 14 testes de sinais de webhooks também passaram em execução direcionada.
- Lint final: 340 arquivos Python e 143 templates conferidos; Prettier e Stylelint passaram.
- `git -c core.whitespace=cr-at-eol diff --check` passou, preservando CRLF preexistente em `core/models.py`.
- Cobertura unitária acima de 95% nos escopos medidos, separada da suíte de integração.

## Python CI matrix — 2026-11-30

A pedido do usuário, a validação foi ampliada para as quatro versões da matriz
em `.github/workflows/ci.yml`. Cada versão usa uma cópia independente do código
local corrigido, incluindo arquivos ainda não commitados, em
`/tmp/babybuddy-pr1202-matrix/<version>`, com `.venv`, SQLite de testes e arquivos
de cobertura próprios. As dependências Node 24.22.3/npm 11.21.3 são compartilhadas
somente para leitura; nenhum banco da aplicação é usado.

Comandos em cada cópia, com `UV_PYTHON=<version>`,
`DATABASE_URL=sqlite:///:memory:` e o Node 24 no `PATH`:

```bash
uv sync --frozen
uv run npx gulp lint
uv run npx gulp coverage
uv run python manage.py makemigrations --check --dry-run --settings=babybuddy.settings.test
```

`DJANGO_TEST_PROCESSES=4` limita concorrência local nas versões 3.11–3.13;
Django usa um processo em 3.14, como no comando automático do CI. Não há redução
da suíte ou exclusões extras. O teste com tag `isolate` é executado pelo Gulp
separadamente, conforme o CI. `BLACK_NUM_WORKERS=2` limita apenas o formatador.

| Python  | Frozen sync | Lint   | Coverage tests          | Migration check     |
| ------- | ----------- | ------ | ----------------------- | ------------------- |
| 3.11.15 | Passou      | Passou | 742 + 1 testes passaram | No changes detected |
| 3.12.13 | Passou      | Passou | 742 + 1 testes passaram | No changes detected |
| 3.13.14 | Passou      | Passou | 742 + 1 testes passaram | No changes detected |
| 3.14.3  | Passou      | Passou | 742 + 1 testes passaram | No changes detected |

Logs por versão: `/tmp/babybuddy-pr1202-matrix/<version>-sync.log`,
`<version>-lint.log`, `<version>-tests.log` e `<version>-migrations.log`.
Esta validação não publica cobertura no Coveralls, não faz deploy de documentação
nem altera regras de proteção do GitHub. O check requerido `test (3.10)` não é
emitido pelo workflow atual; `pyproject.toml` requer Python >=3.11. A regra de
proteção e a aprovação de um revisor com write access continuam independentes
dos testes locais.

Resultado final da matriz: **743 testes passaram em cada uma das quatro versões**, com instalação frozen, lint e checagem de migrações aprovados. Não foram necessárias novas alterações de código nesta ampliação. Após a validação, o usuário autorizou publicar as correções na master do fork para atualizar a PR 1202. Os resultados remotos devem ser verificados separadamente após o push.
