# Tasks

- [x] Shell e workflow atualizados.
- [x] uv run python -m unittest babybuddy.tests.test_release_curl_unit: passou; 17/17 linhas executáveis cobertas.
- [x] Regressões completas e build.
- [x] Commit, push/tag e monitoramento do workflow de publicação.

Build final em Jatobá: `babybuddy-release-check:1.0.9`, sha256:eaa86ea62c6c7a6f8dd51ac4ba0dbf687a8e7c83efb178b2505b7476d435658d. Inicialização em container separado com cópia SQLite sintética: HTTP 200, worker Celery conectado, 2 crianças/1 refeição/2 alimentos/2 porções preservados. Alerta de migração somente do default dinâmico de timezone (America/Sao_Paulo no runtime); `makemigrations --check` no ambiente de desenvolvimento não detectou mudanças. Nenhum banco familiar alterado.

Após reinício: HTTP 200 e worker novamente pronto. Container sintético parado; volume de teste preservado.

Regressão final: `uv run manage.py test --settings=babybuddy.settings.test`: 977 testes passaram. Frontend: 219 testes, typecheck e build passaram. `git -c core.whitespace=cr-at-eol diff --cached --check` sem erros.

Hook de commit corrigido para invocar Gulp por `uv run npm exec`; formatadores aplicados aos arquivos da alteração e artefatos locais excluídos de lint/Git. Hook completo passou (Black, djlint, Prettier e Stylelint).

Publicação: commit `f9c83aae00ede5d4dad7d2ef63e291edcf2f09a6`, branch `feature/release-1.0.9` e tag `v1.0.9` enviados. [Workflow 46532901342](https://github.com/jairomr/babybuddy/actions/runs/46532901342): imagem e deploy concluídos com sucesso. Imagem `ghcr.io/jairomr/babybuddy:1.0.9` publicada; webhook curl aceito. O workflow não verifica a saúde final do serviço EasyPanel; essa confirmação não foi obtida. Arquivos locais de snapshot fora do escopo permaneceram sem commit.
