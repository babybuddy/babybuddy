# Tasks

- [x] Inspecionar contratos e autorização do backend (01/12/2026).
- [x] Implementar status/migração, API e Android, localização e indicação web.
- [x] Validar unitários, integração, migração e concorrência em Docker Jatobá.
- [x] Análise Flutter; 160 testes Dart/widgets e 11 testes nativos aprovados.
- [x] Contrato HTTP Android: dose antiga pulada desaparece de Alertas e permanece
      no calendário como skipped, sem taken_at ou Medication.
- [x] Prévias Android claro/escuro: Pular, confirmação e Não dada.
- [x] APK assinado e download HTTP200.
- [ ] Implantação da API e validação em aparelho físico (não executadas).

## Evidências

Diretório remoto exclusivo: ~/builds/babybuddy-for-android/skip-dose-20261201.
Host confirmado: jairo-Jatoba. Containers limitados: Flutter 4 CPUs/8 GiB;
backend e frontend 3–4 CPUs/5–6 GiB; fixture 2 CPUs/3 GiB; PostgreSQL 1 CPU/2 GiB.
Nenhum teste no computador local ou escrita no banco da família.

- Flutter 3.38.3: imagem babybuddy-flutter:3.38.3,
  sha256:10e5e4b9eec13fa5b1b6c613f30054326b4f2c040f6f8fe26306c54b1992cd2d.
- Backend Python 3.12/Django 5.2.17, uv sync --frozen: imagem
  babybuddy-skip-validation:20261201,
  sha256:26469e55af9f829da87110b7837427638972ca636ec1758b230846369db77b1e.
  Base uv:python3.12-bookworm-slim@sha256:e5b65587bce7de595f299855d7385fe7fca39b8a74baa261ba1b7147afa78e58.
- Frontend Node24: babybuddy-skip-frontend:20261201,
  sha256:67c73a84351cb34e724e710f13e320d6ce2c2c60c7053632ac6234baadf2edc1.
  Base node:24-bookworm-slim@sha256:f3690d9da7fcdea20facb2f14f08cbd0f6e442164d8b4bae44f11e850597b48f.
- Backend base Git 34ac02a00fd1701fd5063f5b6e75609b241e1c55, Android base
  b969d8d71da450427d18da7fa07a0c703544ffd5; fontes de trabalho preservados.
- Unitários Python: 23 testes; cobertura 100% (265 linhas) nos cinco módulos
  de .coveragerc.skip-dose; integração não foi usada no percentual.
- Regressão SQLite: 32 testes iniciais aprovados; depois três testes de upgrade/
  integração aprovados e um caso específico PostgreSQL ignorado no SQLite.
- PostgreSQL18 descartável: 32 testes aprovados, incluindo duas conexões
  concorrentes tentando given/skipped para a mesma ocorrência: apenas um commit.
- Nuxt: seis testes de calendário, cobertura 100% de DoseConfirmation.vue e
  calendar.ts, typecheck aprovado. Catálogo pt-BR compilado e tradução testada.
- Flutter: 160 testes aprovados, 40 condicionais ignorados na suíte comum;
  um contrato HTTP e duas sessões de prévias executados separadamente.
- Robolectric: 11 testes sem falhas, incluindo cancelamento do alarme/aviso da
  dose pulada, preservação de outros alarmes e restauração após reboot.
- Logs no checkout Android em artifacts/skip-dose/: coverage-final.log,
  backend.log, upgrade.log, postgres.log, frontend.log, frontend-types.log,
  validation.log, build.log, native-tests/ e previews/.

Comandos em containers no Jatobá (fontes em /backend ou /workspace):

```sh
uv run coverage run --rcfile=.coveragerc.skip-dose -m django test careplans.tests.test_unit careplans.tests.test_calendar_unit careplans.tests.test_skip_unit --noinput
uv run coverage report --rcfile=.coveragerc.skip-dose
uv run python manage.py test careplans.tests api_v2.tests.test_medication_reports_integration --noinput
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py compilemessages -l pt_BR
uv run npm run test:coverage -- tests/calendar.test.ts --coverage.include=app/components/workspace/DoseConfirmation.vue --coverage.include=app/lib/calendar.ts
uv run npm run typecheck
flutter analyze
flutter test --coverage
flutter test --dart-define=API_TEST_URL=http://babybuddy-mobile-api-test:8000 test/today_alerts_api_integration_test.dart
flutter test --dart-define=PREVIEW=true --update-goldens test/skip_dose_preview_test.dart
./gradlew :app:testDebugUnitTest --no-daemon --max-workers=2
flutter build apk --debug --target-platform android-arm64
```

## Limites da entrega

A API foi validada em backend descartável, não publicada. A instalação em uso
precisa receber o backend com careplans.0005 e a interface compilada para exibir
Não dada na web. Android oferece Pular apenas quando a API envia can_skip=true.
Não alterar/retroceder a migração com ocorrências skipped existentes sem plano
que preserve esses registros; Medication é nulo nessas ocorrências.
Histórico de doses puladas fica no calendário/Remédios, não no Diário de
administrações. Não muda tratamento nem outras ocorrências. Edição posterior de
um tratamento pode refletir seu nome/quantidade no card pulado; horário/status/
autor do registro permanecem persistidos. Não há ação de desfazer nesta entrega.
Visual Android inspecionado; tela completa da plataforma não foi inspecionada
no navegador. Testes unitários verificam o novo texto no componente web.

## Entrega APK

- Versão 0.14.1+24, arm64 debug, applicationId preservado, min29/target36.
- Assinatura persistente preservada: SHA256
  6c51ef95bfb598e28ceec1eab2f1b7ee1e4541dd406ceaa7721a67130166a172.
- APK SHA256 c16ca5d01648e0ff7f529e916f05c6d2f99bac7977e786e25d3953b271e64841.
- Download LAN HTTP200: http://192.168.10.1:18765/Maria-Morgana-0.14.1.apk.
  Alias Maria-Morgana.apk atualizado; versões anteriores preservadas.
- Última alteração somente de testes: conferir cancelamento nativo após
  confirmação, sem confundir chamadas de atualização de perfil com cancelamento.
  Cinco testes específicos e análise novamente aprovados em final-check.log.
- Seis prévias finais inspecionadas: botão, confirmação e Não dada, claro/escuro.
- Containers de backend/PostgreSQL e rede de teste exclusivos removidos.
- Backend não publicado; fontes/migração prontos no projeto irmão. Sem push,
  alteração de banco real, teste físico ou publicação em loja.

Manifesto Android SHA256: a4556ed68fe9f8ba3ac5158c05d197a82e989c037874cab152d1dd9ef615a044.
Manifesto backend SHA256: 62bb520043de7af5dba9c0aaca4a3c5ca35ee1e6621834077f51c3d956397584.

## Publicação autorizada — 01/12/2026

Usuário autorizou publicar a API após entrega do APK. Preparar versão1.0.12,
branch/tag próprias, pipeline release existente e verificação do serviço público.
Arquivos locais de snapshot fora do escopo não entram na publicação.

### Validação da release1.0.12

Snapshot remoto: ~/builds/babybuddy-for-android/skip-release-20261201.
Regressão completa: 999 testes, sem falhas, um caso PostgreSQL ignorado no
SQLite (concorrência PostgreSQL já aprovada no incremento). Migrações sem
divergência. Frontend:223 testes, typecheck e build aprovados.

A primeira execução revelou dados WHO ausentes apenas na transferência de
validação (exclusão rsync de data demasiado ampla), catálogo pt-BR não compilado
e lista explícita OpenAPI desatualizada. A cópia foi corrigida, django.mo foi
compilado no Docker e incluído, e o teste de rotas agora cobre skip e a rota
feeding-summary já existente. A nova execução completa passou.

Hook de commit executado no Jatobá como uv run npm exec -- gulp lint; a chamada
local do hook deve ser desativada para respeitar a regra de não rodar ferramentas
de validação neste computador. Logs no checkout Android: release-final.log,
release-lint.log e release-frontend.log. Publicação via tagv1.0.12, pipeline
Container Release existente.

### Publicação verificada

Tagv1.0.12 e branch feature/skip-medication-dose-1.0.12 enviadas atomicamente;
commit b787a7e3476f025663f6a8d8f5edb30f2b07d44d conferido no remoto.
Workflow https://github.com/jairomr/babybuddy/actions/runs/46641422829 concluiu
imagem e deploy com sucesso. API pública passou a documentar
/api/v2/treatments/{treatment_id}/skip/. Frontend trocou buildId de
24d9d038-2d8d-4856-8609-6bd4ade386fd para
19bf994d-92ac-4c8f-b514-68b34b906def, bundle D0QLnUTt.js com skipped/Not given.
O primeiro GET após o webhook ainda mostrou a versão anterior; nova leitura
com query de release confirmou a troca. Sem gravações de cuidados em produção.
Inicialização da imagem executa migrate com check=True antes de servir a API;
não foi feita consulta direta ao banco nem teste físico do botão.

### Versão principal3 — pedido adicional

Em01/12/2026 o usuário pediu versão3.0.0 e confirmou manter /api/v2/.
Alteração somente nos metadados de versão; contratos e comportamento da1.0.12
preservados. A regressão de999 testes/223 frontend continua aplicável ao mesmo
código. Verificar lockfile no Docker e publicar pelo pipeline existente.

Versão3.0.0 publicada: commit edcc091ede4f989e31bb47a723848c0c66adcf53,
tag v3.0.0 e branch feature/release-3.0.0. uv lock --check aprovado no Docker.
Workflow https://github.com/jairomr/babybuddy/actions/runs/46642952784:
imagem e deploy concluídos com sucesso. Leitura pública confirmou novo buildId
bebb8f64-6044-44c9-8192-0b523e05ac21, bundle com skipped/Not given e rota skip
no OpenAPI. Contrato permanece API v2 (info.version 2.0.0), como solicitado;
3.0.0 é a versão da aplicação. Nenhuma gravação de cuidados em produção.
