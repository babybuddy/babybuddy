# Care Event Stream — Tasks

- [x] Inspecionar autenticação, permissões, runtime e contratos.
- [x] Implementar marcadores e SSE.
- [x] Testes unitários, cobertura >=95% e integração.
- [x] Contrato HTTP com cliente Flutter e evidências.
- [x] Documentação da API e indexação.
- [ ] Implantação (não solicitada nesta tarefa).

## Evidências — 02/12/2026

Host confirmado `jairo-Jatoba`; fontes em
`~/builds/babybuddy-for-android/sse-20261202/backend`.
Origem: HEAD `edcc091ede4f989e31bb47a723848c0c66adcf53`, com alterações anteriores
preservadas. Fontes da tarefa ainda não commitados/publicados.
Docker `babybuddy-sse-test:20261202`, ID
`sha256:7f8282157e7f85d20a2cea8c12f6207ece7f612eebaf5238c52a16da3d8d6b77`.
Base uv0.9.11/Python3.13.9; dependências via `uv sync --frozen --no-install-project`.
Validação em container com limite de3CPUs/4GiB; nenhum teste na estação local.

- `uv run coverage run --rcfile=.coveragerc.care-events manage.py test api_v2.tests.test_care_events_unit`:
  sete testes; relatório `uv run coverage report --rcfile=.coveragerc.care-events`:
  98/98 linhas,100%, incluindo migração0057. Integração não compõe essa cobertura.
- `uv run manage.py test api_v2.tests.test_care_events_integration api_v2.tests.test_routing api_v2.tests.test_connected_apps_integration api_v2.tests.test_app_pairing_integration api_v2.tests.test_dashboard_unit api_v2.tests.test_dashboard_integration`:
  32 testes aprovados. SQLite descartável: create/edit/delete, rollback, feeding,
  timer, permissões, logout e revogação de ConnectedApp; demais testes são regressões.
- `uv run manage.py makemigrations --check --dry-run`: nenhuma mudança de modelo.
  Na execução inicial, banco sandbox normal inexistente gerou aviso de leitura de
  histórico; migração real foi aplicada com sucesso no banco HTTP descartável.
- HTTP: Gunicorn2workers x4threads e Nginx1.28, buffering padrão respeitando
  X-Accel-Buffering:no. Teste Flutter `care_events_api_integration_test.dart`
  aprovado em7s: sessão distinta cria fralda, SSE invalida, widgetRecords relê hora,
  Last-Event-ID recebe ready, exclusão invalida, logout encerra stream.
  Sem alterações na instalação da família. Não é teste de implantação pública.

Logs na cópia Android: `artifacts/sse/backend-final.log`,
`backend-validation.log`, `mobile-validation.log`. Primeira regressão de rotas
apontou a nova rota ausente na lista esperada; lista atualizada e32testes repetidos
com sucesso. Banco SQLite/tabelas SSE foram criados em /tmp do container isolado.

Não houve build da imagem de produção, publicação, migração em produção ou teste
PostgreSQL nesta tarefa. Nginx/Gunicorn de teste comprovam o contrato de streaming,
não a configuração do proxy público atual.
