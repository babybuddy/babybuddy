# 056 — Tasks

- [x] Escopo Android + API autorizado; contratos e modelos inspecionados.
- [x] Regras, serviço transacional, mixin, migração e histórico implementados.
- [x] Testes unitários e integração inicial:12 passaram no Docker Jatobá.
- [x] Cobertura unitária >=95% e regressões.
- [x] Contrato HTTP Flutter e análise.
- [x] APK Android3.4.0+43 assinado e entregue na LAN.
- [ ] Fluxo normal do aplicativo conectado a backend de testes.

Destino: ~/builds/babybuddy-for-android/simultaneous-pumping-20261205/backend.
Imagem babybuddy-pumping-test:20261205, construída do Dockerfile uv fixado do
runner Android. 4 CPU/6 GiB. uv sync --frozen --offline aprovado usando cache
existente; primeira tentativa de download falhou com tls handshake eof.
Venv exclusivo babybuddy-pumping-venv, sem banco/volumes da família.
Unidades e integração iniciais foram executadas juntas somente como smoke;
esta execução não é evidência de cobertura unitária.

## Verificação final do backend

- Fontes: master 1738e1a02248d5174720f6b8296723a013915f53 +diff desta feature;
  alterações documentais preexistentes de054/055 preservadas.
- Imagem: sha256:050eddadb2cb0d91b4dd96c4398fb52a4e74fa9819dae6e3b066c54e85a449a7.
- 29 testes exclusivamente unitários aprovados, com dependências ORM simuladas.
- 134 linhas executáveis nos cinco módulos novos, 100% cobertas: core/simultaneous_pumping,
  core/simultaneous_pumping_service, core/simultaneous_pumping_forms,
  dashboard/simultaneous_pumping, api/simultaneous_pumping.
- As 14 linhas executáveis adicionadas/alteradas em core/models.py, core/forms.py,
  dashboard/read_model.py e api/serializers.py também cobertas pela mesma suíte.
  Declarações/migração conferidas por makemigrations --check e bancos reais.
- 26 integrações/regressões aprovadas separadamente em SQLite e PostgreSQL 18,
  ambos descartáveis. Incluem transação, consumo de timer, ausência de permissão,
  repetição, criação, edição, remoção e compatibilidade com alimentos/lados.
- Contrato HTTP Flutter aprovado em backend com sessão real, dados sintéticos
  e perfil pt-br: três mamadas/extrações, releitura, edição e total de3 extrações.
- Catálogos pt/pt_BR:17 mensagens novas validadas e compiladas no Docker.
  Babel também apontou 9/8 problemas preexistentes nos catálogos completos;
  nenhum envolve as novas mensagens. Não alterados fora do escopo.

Comandos principais dentro do Docker (uv sync --frozen --offline aprovado):

```sh
uv run --offline python manage.py makemigrations --check --dry-run
uv run --offline coverage erase
uv run --offline coverage run --source=core.simultaneous_pumping,core.simultaneous_pumping_service,core.simultaneous_pumping_forms,dashboard.simultaneous_pumping,api.simultaneous_pumping,core.models,core.forms,dashboard.read_model,api.serializers -m django test core.tests.test_simultaneous_pumping_unit core.tests.test_breast_side_unit api_v2.tests.test_dashboard_unit --noinput
uv run --offline coverage json -o expression-unit-coverage.json
uv run --offline coverage report --include=core/simultaneous_pumping*,dashboard/simultaneous_pumping.py,api/simultaneous_pumping.py --fail-under=95
uv run --no-sync python manage.py test core.tests.test_simultaneous_pumping_integration core.tests.test_breast_side_integration core.tests.test_food_catalog_integration api_v2.tests.test_workspace_integration --noinput
```

O último comando foi executado uma vez por banco, via DATABASE_URL para o banco
isolado. Logs e cobertura copiados para artifacts/simultaneous-pumping/ no
checkout Android. Não houve implantação da API, alteração da base da família,
commit ou push. Migração 0060 deve ser aplicada junto da futura implantação.
