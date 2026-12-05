# 053 — Tasks

- [x] Inspecionar contratos atuais e confirmar repetição enquanto ativo.
- [x] Registrar semântica, limites e fonte conceitual sem prescrição pediátrica.
- [x] Implementar persistência, agenda compartilhada e API de ativação.
- [x] Integrar gestão web e Android com localização.
- [x] Testar unidade/cobertura >=95%, integração e regressões.
- [ ] Comparar telas e registrar evidências visuais reais.
- [x] Compilar APK e documentar estado local versus publicado.

## Validation — 2026-12-04

Implementado localmente; nenhuma publicação, instalação ou implantação realizada.

Python: 35 testes unitários passaram; 355/355 linhas (100%) em
careplans.treatment_management, core.medications.domain.treatment_mode,
api_v2.treatment_management, careplans.forms, careplans.administrations,
careplans.queries e reports.medication_care. Evidências em evidence/.
Comando: `uv run coverage run --rcfile=/dev/null --data-file=/tmp/treatment-unit.coverage --source=careplans.treatment_management,core.medications.domain.treatment_mode,api_v2.treatment_management,careplans.forms,careplans.administrations,careplans.queries,reports.medication_care -m django test careplans.tests.test_treatment_management_unit careplans.tests.test_calendar_unit careplans.tests.test_skip_unit careplans.tests.test_unit api_v2.tests.test_medication_reports_unit --settings=babybuddy.settings.test --noinput`.

Regressão/integração: `uv run python manage.py test careplans api_v2.tests.test_medication_reports_unit api_v2.tests.test_medication_reports_integration --settings=babybuddy.settings.test --noinput`:
47 testes, 46 passaram e 1 teste específico de concorrência PostgreSQL ignorado.
Migração declarativa verificada pelo teste de upgrade e por makemigrations --check.
Black e git diff --check passaram.

Web: `uv run npm test`: 245 testes/41 arquivos passaram.
`uv run npm run typecheck` e `uv run npm run build` passaram.
Cobertura ampliada: `uv run npm run test:coverage -- --coverage.include='app/lib/treatmentFields.ts' --coverage.include='app/components/workspace/{TreatmentControls,DataForm,DoseConfirmation,MedicationWorkspace,AgendaEntry}.vue'`.
245 testes passaram; 162/166 linhas (97,59%) no conjunto medido, incluindo
componentes existentes alterados. Evidência: evidence/frontend-unit-coverage.json.

Android: validação e APK em Docker/Jatobá, documentados na feature 047 do repositório
Android. Nenhum build Flutter local.

## Pending visual verification

CUA retornou apps e navegadores vazios; não foi possível abrir o formulário clássico
nem comparar as telas web. ADB não encontrou dispositivo nesta conversa e Jatobá
não tem KVM. Testes de widgets não substituem inspeção visual.
A validação visual permanece pendente; não declarar paridade visual concluída.

## Git publication validation

Conteúdo isolado das outras alterações locais. Suíte incluindo contrato OpenAPI:
53 testes, 52 passaram e 1 teste de concorrência PostgreSQL ignorado.
Comando: `uv run --active --no-sync python manage.py test careplans api_v2.tests.test_medication_reports_unit api_v2.tests.test_medication_reports_integration api_v2.tests.test_routing --settings=babybuddy.settings.test --noinput`.
Nenhuma alteração aplicada ao servidor em execução.
