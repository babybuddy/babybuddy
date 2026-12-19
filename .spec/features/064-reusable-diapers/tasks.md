# Reusable Diapers — Validation

17/12/2026, Podman no Jatobá em ~/builds/babybuddy-for-android/reusable.Kh2oQu.
Imagem localhost/bb-api-check:066 (12fdddf32798), Python 3.13 e uv 0.9.11,
uv sync --frozen --no-install-project. Sem alterações em produção.

- uv run --no-sync python manage.py makemigrations --check --dry-run core
  sem pendências. Migração 0064_diaperchange_reusable aplicada no banco isolado.
- uv run --no-sync coverage run --source=core,api,api_v2,dashboard,audit manage.py test
  core.tests.test_diaper_inventory_unit api_v2.tests.test_bath_care_unit
  core.tests.test_diaper_size_rash_unit. 38 testes passaram. uv run --no-sync
  coverage json e uv run --no-sync python changed.py mediram 18/18 linhas
  executáveis da alteração (100%). Inclui o modelo, a migração, o formulário,
  a projeção e a contabilização. As entradas de listas e dicionários em
  core/forms.py, audit/registry.py, api/serializers.py e dashboard/read_model.py
  não são contadas como instruções independentes pelo coverage.
- uv run --no-sync python manage.py test core.tests.test_diaper_inventory_integration
  api_v2.tests.test_bath_care_integration core.tests.test_diaper_size_rash_integration.
  SQLite passou em 20, com duas verificações exclusivas de PostgreSQL ignoradas.
  PostgreSQL 16 passou nas 22, incluindo as concorrentes.
- Cliente Flutter com API v2 isolada e dados sintéticos. Entrada de 30 unidades,
  uma troca reutilizável sem estoque associado e uma descartável com estoque
  associado. Apenas um movimento de saída (-1), saldo final 29.

## Publication validation — 2026-12-19

Publicação autorizada após incompatibilidade observada no Android. Base isolada
origin/master af5fd597; versão 3.8.3. Podman no Jatobá, imagem
localhost/bb-api-check:066, checkout ~/builds/bb-reusable-release montado em /app.
`uv sync --frozen --no-install-project` aprovado. Migrações sem pendências,
catálogos pt/pt_BR compilados e Black aprovado nos 13 arquivos Python envolvidos.
Suíte selecionada de unidade e integração: 60 testes, 2 ignorados exclusivos de
PostgreSQL. Medição separada: 38 testes unitários aprovados, `coverage run
--rcfile=/dev/null --source=core,api,api_v2,dashboard,audit manage.py test`,
18/18 linhas executáveis alteradas cobertas (100%), incluindo migração.
Nenhum cálculo clínico novo; o consumo de estoque exclui reutilizáveis.
Publicação e verificação do servidor em andamento.

Tag v3.8.3 publicada no commit 1649e805. Workflow Container Release
50476831794 concluiu imagem e implantação com sucesso. API /api/v2/health/
retornou 200 e status ok após implantação. Teste de contrato DRF atualizado no
commit fe748505 para o campo adicional: 8 testes DiaperChangeAPITestCase passaram.
A matriz completa foi reiniciada em 50477268154. Consulta autenticada de produção
não validada: credencial configurada retornou 401; nenhum registro familiar criado.
O aplicativo já oferecia esta opção antes do servidor. Para entregas futuras com
dependência de API, publicar e verificar o suporte do servidor antes de distribuir
o aplicativo que expõe a função.

CI 50477268154: lint e suíte completa aprovados nas quatro versões de Python
3.11, 3.12, 3.13 e 3.14. Publicação do servidor concluída; teste de salvamento
na conta de produção permanece não realizado por falta de acesso autenticado.
