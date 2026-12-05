# 058 — Tasks

- [x] Autorização, contratos e fontes verificados.
- [x] Método e limites documentados.
- [x] Implementar modelo/formulários, projeção e integração Flutter.
- [x] Unitários e cobertura >=95% do código novo/alterado.
- [x] Integração SQLite/PostgreSQL e contrato HTTP Android.
- [x] Análise/build Flutter e verificação da assinatura.
- [ ] Fluxo conectado em dispositivo Android (depende de destino disponível).

## Backend validado no Docker Jatobá

Destino: /home/jairomr/builds/babybuddy-for-android/diaper-size-rash.qALuLB/backend.
Imagem babybuddy-pumping-test:20261205,
sha256:050eddadb2cb0d91b4dd96c4398fb52a4e74fa9819dae6e3b066c54e85a449a7.
2 CPU/4 GiB, venv persistente somente leitura. uv sync --frozen --offline --check
conferiu 155 pacotes sem mudanças; migração consistente e Black aprovados.

35 unitários aprovados. 90 linhas de core.diaper_size_forecast,
core.diaper_size_services e core.diaper_care_forms com cobertura 100%.
27 linhas executáveis adicionadas nos módulos existentes também 100%, verificadas
contra diff. Não se trata de cobertura global nem de cobertura de integração.

SQLite: 39 testes, 36 aprovados e 3 condicionais de concorrência ignorados.
PostgreSQL 18 descartável: 28 aprovados, incluindo concorrência do estoque.
Comandos principais (uv run --no-sync no Docker):

```sh
uv run --no-sync python manage.py makemigrations --check --dry-run
uv run --no-sync coverage run --source=core.diaper_size_forecast,core.diaper_size_services,core.diaper_care_forms,core.diaper_inventory_services,core.models,core.forms,dashboard.read_model,api.serializers,api_v2.diaper_inventory -m django test core.tests.test_diaper_size_rash_unit api_v2.tests.test_bath_care_unit core.tests.test_diaper_inventory_unit --noinput
uv run --no-sync coverage report --include=core/diaper_size_forecast.py,core/diaper_size_services.py,core/diaper_care_forms.py --fail-under=95
uv run --no-sync python manage.py test core.tests.test_diaper_size_rash_integration core.tests.test_diaper_inventory_integration api_v2.tests.test_bath_care_integration api_v2.tests.test_workspace_integration api_v2.tests.test_offline_integration --noinput
```

Logs e cobertura no checkout Android em artifacts/diaper-size-rash/.
Nenhuma publicação, implantação ou gravação no banco da família.

Contrato HTTP Android: três cenários aprovados em backend sintético, incluindo
faixas médias, prazo, registro/releitura de “Assadura: Intensa” e replay offline.
Catálogos novos pt/pt_BR conferidos e compilados no Docker; sem revisão integral
das traduções preexistentes. Flutter analyze sem problemas, 303 testes Flutter
aprovados/63 condicionais ignorados e 32 Robolectric aprovados. Evidências
completas na feature059 do app. Nenhuma prova de fluxo físico conectado.

APK ARM64 3.6.0+48 compilado em 141,7s e assinatura preservada; checksum
962d13cce4827645aa2599536fcc2956c17f96bf42c90ca12d6de0df89df5e67.
Implementação e validação automatizada concluídas. Publicação/implantação e
validação física permanecem pendentes. Aplicar core.0062 antes de distribuir
este APK para usar os novos campos. A migração não altera valores históricos
nem saldos; intensidade histórica fica vazia (não informado).
