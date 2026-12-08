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
Nessa etapa inicial não havia publicação ou implantação; nenhuma gravação de
cuidados foi feita no banco da família. Publicação posterior registrada abaixo.

Contrato HTTP Android: três cenários aprovados em backend sintético, incluindo
faixas médias, prazo, registro/releitura de “Assadura: Intensa” e replay offline.
Catálogos novos pt/pt_BR conferidos e compilados no Docker; sem revisão integral
das traduções preexistentes. Flutter analyze sem problemas, 303 testes Flutter
aprovados/63 condicionais ignorados e 32 Robolectric aprovados. Evidências
completas na feature059 do app. Nenhuma prova de fluxo físico conectado.

APK ARM64 3.6.0+48 compilado em 141,7s e assinatura preservada; checksum
962d13cce4827645aa2599536fcc2956c17f96bf42c90ca12d6de0df89df5e67.
Implementação e validação automatizada concluídas. Publicação/implantação foram
autorizadas posteriormente e estão registradas abaixo; validação física pendente.
Aplicar core.0062 antes de distribuir este APK. A migração não altera valores históricos
nem saldos; intensidade histórica fica vazia (não informado).

## Preparação da publicação — 05/12/2026

Usuário autorizou publicar API e app. API 3.5.0, commit
`9b9d0cd6107c5620a9f43f8584a6c2fa3da14d3f`, enviado a master e tag v3.5.0.
Android 3.6.0+48, commit `77daff89eb352e2d408b3a50da045bd4faf3be72`, em main.

Suíte completa antes da publicação, no Docker Jatobá:

- Destino exclusivo: `/home/jairomr/builds/babybuddy-for-android/diaper-release.eRcn4c`.
- Imagem `babybuddy-expression-lint:20261205`, digest
  `sha256:f156c0163fedd60fff0a04965dfff003476868584ea13c08c0dc66a6de9034aa`.
- Limites de 4 CPU/6 GiB; SQLite isolado, sem dados da instalação da família.
- `uv sync --frozen --offline --check`, `uv run gulp lint` e
  `uv run gulp coverage` aprovados (Gulp executado pelo binário Node local).
- 1.198 testes em 81,362 s, cinco condicionais ignorados, e um teste isolado aprovado.
- O teste de resposta completa da API legada foi atualizado com o campo vazio.
  A primeira cópia omitia reports/data; a cópia final usa `git ls-files` e inclui
  essas referências, sem banco, credenciais ou saídas de build.
- Log no checkout Android: `artifacts/diaper-size-rash/api-release-check.log`.

Pipelines: CI 47574686459 e Container Release 47574690360. Resultado de implantação
e publicação do APK registrado abaixo após verificação efetiva.

O CI inicial parou no Black do Python 3.14: o bloco `with` de um teste recebeu
formatação diferente da execução no Python 3.13. O commit `852d6bf0` usa blocos
aninhados equivalentes; Black e os nove testes do módulo passaram no Docker.
A correção altera somente teste; a tag v3.5.0 e o código de produção não mudaram.

## Implantação e atualização verificadas

Container Release [47574690360](https://github.com/jairomr/babybuddy/actions/runs/47574690360)
aprovou image/deploy. Imagem `ghcr.io/jairomr/babybuddy:3.5.0`, digest
`sha256:2a8c9147bd96d1ab8c73ffc84632d1a4aa120974eb7d6845e14f8f0058887747`.
Após 502 transitório na troca, servidor respondeu health ok, formulário com
vazio/mild/moderate/severe, size_forecast e leitura do histórico sem erro de coluna.
Consultas de cuidados somente leitura; nenhuma troca sintética na instalação da família.

APK 3.6.0+48 publicado como release 9 em 05/12/2026 às 22:07:43 UTC.
Download autenticado com 45.783.875 bytes e SHA256 igual ao APK homologado;
certificado preservado. Endpoint app-updates oferece release 9 ao app versão 47.
Evidências JSON no checkout Android em artifacts/diaper-size-rash/.
Publicação concluída; validação física Android permanece pendente.

Matriz corrigida [47574890082](https://github.com/jairomr/babybuddy/actions/runs/47574890082):
testes, lint e envio de cobertura aprovados em Python 3.11, 3.12, 3.13 e 3.14,
no commit `852d6bf0242733a7a7fa6de6e87f5648a272119e`.

## Correção do corte indevido — 05/12/2026

O usuário rejeitou o corte de 30 dias e pediu uma previsão direta da troca.
API 3.5.1 remove corte/expiração e retorna prazo/data para projeções distantes.
O app 3.6.1+49 destaca P → M, dias e data, sem datas intermediárias de pesagem.
O término do estoque já não tinha corte futuro; sua fórmula permanece igual.

Destino exclusivo: `/home/jairomr/builds/babybuddy-for-android/diaper-forecast-fix.zllAaR`.
Mesma imagem babybuddy-expression-lint:20261205 e digest documentados acima;
4 CPU/6 GiB, SQLite isolado. Dependências frozen conferidas, Black/Prettier/lint
aprovados. Onze testes unitários aprovados; core.diaper_size_forecast com 43
linhas executáveis e 100% de cobertura. Regressões: 84 dias, pesos antigos,
nova pesagem recalculando a data e projeção fora da capacidade do tipo date.
Suíte completa: 1.200 testes com cinco condicionais ignorados, mais um teste
isolado aprovado. Contrato de estoque agora cobre prazo de 84 dias e horizonte nulo.
Logs e scripts no checkout Android: artifacts/diaper-forecast-fix/.
Publicação da correção e validação Android registradas após a conclusão abaixo.

CI backend 47580533961 aprovado integralmente no commit a33e6a90301aa0b5a3ad5fcf54ff217ef5588dc5,
Python 3.11/3.12/3.13/3.14. Linha alterada do schema horizon_days coberta pelos
unitários; projeção com 100% de cobertura. Android: 303 testes e três contratos
HTTP reais aprovados em backend descartável, incluindo previsão de 84 dias.
APK 3.6.1+49 compilado com assinatura preservada; evidências na feature059 do app.

API 3.5.1 implantada pelo pipeline 47580537153 (image/deploy aprovados), imagem
`sha256:0ba74da5527c570b6185831b12ee70fb3c3100f035179f4c930f4065d88d0002`.
Leitura autenticada do servidor após implantação confirmou estimated, prazo
de 84 dias, data 27/02/2027 e horizon_days nulo. Nenhuma pesagem/cuidado foi
gravada para testar o servidor. O usuário pediu separadamente Cólica no catálogo:
tipo 6 criado via API e opção confirmada no formulário, inclusive após implantação.
App 3.6.1+49 publicado como release 10; download/hash/certificado e oferta de
atualização à versão 48 conferidos. Evidências na feature059 do app.

## Peso estimado na área de Peso — 05/12/2026

Solicitação do usuário: mover o peso estimado do card de fraldas para Peso.
Valor apresentado como métrica própria no relatório de Peso, separado da última
medição; sem gravar Weight nem acrescentar ponto à série medida. O relatório
continua autorizado por permissão de Peso e não depende de acesso a fraldas.
Helper estimate_on compartilhado preserva a fórmula da previsão de tamanho.

Validação no Docker Jatobá, destino exclusivo
`/home/jairomr/builds/babybuddy-for-android/weight-estimate-view.HnyITR`, imagem
babybuddy-expression-lint:20261205 e digest já documentado; 4 CPU/6 GiB.
28 unitários aprovados, 194 linhas executáveis de core.diaper_size_forecast,
reports.care_analysis, reports.care_analysis_queries e reports.care_infographics
com 100% de cobertura. Suíte completa: 1.203 testes, cinco condicionais ignorados,
mais o teste isolado; lint e dependências frozen aprovados.
Regressões para medido/estimado separados, data consultada, valores inválidos,
ausência de amostra, preservação de registros/série e permissão exclusiva de Peso.
Logs e cobertura no checkout Android: artifacts/weight-estimate-view/.
API 3.5.2 e app 3.6.2+50; publicação registrada após confirmação abaixo.

A verificação ativa da API 3.5.2 encontrou valor 3,53 kg correto, mas rótulo
Estimated weight em inglês: os catálogos .mo versionados não acompanhavam os .po
alterados. Catálogos pt/pt_BR compilados no Docker e incorporados à API 3.5.3.
Novo teste verifica o rótulo e o valor localizados usando os catálogos compilados.
29 unitários aprovados após a correção; Black e dependências frozen conferidos.
Log: artifacts/weight-estimate-view/compiled-translations.log no checkout Android.

API 3.5.3 implantada: commit 74dc2ffee9bc4eb788f8d6aff88268eb718a8139,
tag v3.5.3, Container Release 47582643651 com image/deploy aprovados. Imagem
`sha256:cd877227a559a6eb2f9ee438e1fe1ead32a58c04cdf48c70651ab58e763834c3`.
Leitura autenticada após implantação confirmou health ok e métrica
"Peso estimado", "3,53 kg", "05/12/2026" no relatório de Peso. A previsão de
fraldas permanece em 84 dias, 27/02/2027, sem horizonte limitante. Nenhuma
pesagem/cuidado foi gravada na instalação para validar esta mudança.

APK 3.6.2+50 publicado como release 11 no atualizador. Download autenticado com
SHA256 idêntico ao APK homologado e oferta à versão 49 com o certificado existente
conferidos. Android: 305 testes Flutter e três contratos HTTP reais aprovados;
evidências na feature059 do app. Validação física da tela conectada pendente.

CI 47582640002 aprovado nos quatro jobs Python 3.11/3.12/3.13/3.14 sobre o
commit 74dc2ffee9bc4eb788f8d6aff88268eb718a8139: 1.204 testes, mais o teste
isolado. O teste adicional protege o rótulo nos catálogos compilados.
