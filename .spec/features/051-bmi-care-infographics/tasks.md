# Tasks

- [x] Inspecionar regras existentes e fonte OMS.
- [x] Implementar proveniência, card e integração.
- [ ] Validar unidades/cobertura >=95%, integrações e apresentação.
- [ ] Publicar e verificar site/APK; registrar limites reais.

Validation2026-12-04: unit suite97 tests passed; six complete production modules
in .coveragerc.bmi-care,400/400 lines100%. Unit-only JSON data/bmi-care-unit.json.
Command: DATABASE_URL=sqlite:///:memory: uv run coverage run
--rcfile=.coveragerc.bmi-care manage.py test reports.tests.test_bmi_care_unit
reports.tests.test_bmi_window_unit reports.tests.test_care_analysis_unit
reports.tests.test_care_infographics_unit reports.tests.test_pdf_unit
reports.tests.test_feeding_summary_unit reports.tests.test_milestone_reports_unit
api_v2.tests.test_reports_unit api_v2.tests.test_measurement_units_unit
api_v2.tests.test_medication_reports_unit api_v2.tests.test_insights_unit
api_v2.tests.test_child_reference_unit api_v2.tests.test_activity_reports_unit
api_v2.tests.test_event_history_unit --settings=babybuddy.settings.test --noinput.
Separate integration:8 tests passed, BMI care/window/reference and care_analysis.
Frontend:6 targeted tests passed (vitest careInsights.test.ts); no Vue source change.
Visual: actual Vue component SSR synthetic preview inspected1280light/375dark,
BMI detail expansion and no horizontal overflow. Screenshots bmi-web-light.png and
bmi-web-mobile.png under output/care-infographics. Full authenticated app unavailable.
PDF: regenerated output/pdf/care-infographics-preview.pdf; all4 rendered pages
inspected, BMI on page3 with source dates, WHO reference and method caveats.
No physical Android device available. Source measurement/chart contracts preserved.
