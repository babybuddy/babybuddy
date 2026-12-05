# Tasks

- [x] Inspecionar regras existentes e fonte OMS.
- [x] Implementar proveniência, card e integração.
- [x] Validar unidades/cobertura >=95%, integrações e apresentação.
- [x] Publicar e verificar site/APK; registrar limites reais.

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

Final source validation: isolated tree90b433a2ac9027a0222d74dc1f6be770ab5f523e,
1092 tests passed (1 skipped),230.673s. `uv run npm exec -- gulp lint` and
`uv run mkdocs build --strict` passed. Logs output/care-infographics/bmi-isolated-*
and bmi-docs.log. Concurrent feature050 excluded using staged-tree validation.
Source commit7b4dbb61, tag3.1.5. Final URL verification found the BMI WHO page uses
/toolkits/, unlike the existing /tools/ prefix. Server patch3.1.6 corrects this
link only;97 unit tests rerun successfully,400/400 lines100%, with exact URL
regression assertion. PDF regenerated, changed page3 visually checked.
Android3.1.5+37 is unchanged by the server-only link correction.16 targeted tests
passed, analyze clean, release build90.8s. Versioned download fully verified:
SHA25617b371c273f925e14d1eb6a440345735d5b0904987169dd28ec39f7bed76fbfd.
Android sourcebc74786 pushed. No physical device/authenticated family flow tested.

Final publication confirmed2026-12-04: server3.1.6 workflow47359362171,
image/deploy success; public site HTTP200 with new build
ca16c511-4c83-445c-8b05-6ae379a1c9de (previous3.1.5 build
56caae25-6817-4054-bbff-5974e8085e2c). Android3.1.5+37 versioned file and
babybuddy.apk alias on Jatobá verified by full download and SHA256
17b371c273f925e14d1eb6a440345735d5b0904987169dd28ec39f7bed76fbfd.
Server patch changes only the WHO link; no APK source behavior changed.
