# Tasks

- Contratos e fonte NIST inspecionados; critério inicial comunicado ao usuário.
- Implementação e validação em andamento; sem implantação pública da nova regra.

## Final rule and validation

Decisão final: até7dias de histórico, sem esperar7dias, média global por criança
independente de tamanho. Tamanho seleciona saldo, sem reiniciar a amostra.
Implementação modificou somente regra pura; API e persistência conservadas.
Docker Jatobá babybuddy-update-validation:20261204,
sha256:5960b5307497b63faf1672be8f01457cbc0d1529d7c8acd05510dc9d8de86a8a;
destino builds/babybuddy-for-android/diaper-stock-20261204/backend;2CPU/4GiB.

`uv run --no-sync coverage run --rcfile=/dev/null --source=core.diaper_inventory
manage.py test core.tests.test_diaper_inventory_unit --settings=babybuddy.settings.test --noinput`:
20testes aprovados; `coverage report --rcfile=/dev/null --fail-under=95`:23/23linhas,
100%. Configuração explícita também no report evita filtros da cobertura global.

`uv run --no-sync manage.py test core.tests.test_diaper_inventory_integration
--settings=babybuddy.settings.test --noinput`:16casos,14aprovados e2ignorados
(concorrência PostgreSQL não disponível nesta execução SQLite). Regressões incluem
baixa única ao criar, não duplicar em edição, restorno, rollback, alerta, CSRF e
permissões. Novo cenário P47/M106 troca paraM mantendo média, previsão imediata,
registro reduz apenasM para105 e edição não desconta novamente.

Fontes formatados com Black no mesmo Docker. Sem implantação da regra no servidor
público e sem testes de escrita no banco familiar.
