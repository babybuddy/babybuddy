# Features

- [053 — Ongoing Treatment Alerts](053-ongoing-treatment-alerts/spec.md): implemented locally; visual verification pending; open-ended treatments and activation-controlled recurring reminders.

- [052 — Today Diaper Tags](052-today-diaper-tags/spec.md): implemented locally; five frequent tags and search, tests/APK passed, connected visual verification pending.

- [051 — Automatic Care Timer Transitions](051-automatic-care-timer-transitions/spec.md): draft — planning only; automatic care transitions and optional simultaneous milk expression in mL, with passive/active methods.

The features below record the planning, implementation and validation of improvements.

Each feature has its own subfolder named `NNN-english-feature-name`.
Start at `001` and use lowercase English words separated by hyphens, for example
`001-feeding-reminders`. This example is not an already planned feature.
The feature title must also be in English; the description may be in Brazilian
Portuguese. Source code must follow the conventions in [AGENTS.md](../../AGENTS.md).

Copy the `_template` folder when starting a plan:

```text
.spec/features/
├── README.md
└── _template/
    ├── spec.md
    ├── plan.md
    └── tasks.md
```

- [spec.md](_template/spec.md): problem, requirements, acceptance criteria and decisions.
- [plan.md](_template/plan.md): technical solution, impacts and validation strategy.
- [tasks.md](_template/tasks.md): execution steps and completion evidence.

`_template` is only a reusable structure; it does not represent a planned feature.
When creating a feature, add a link to its `spec.md` below.

| ID  | Feature / specification                                                      | Status                           | Priority                                                                                                                                |
| --- | ---------------------------------------------------------------------------- | -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 001 | [Ninja API Foundation](001-ninja-api-foundation/spec.md)                     | completed                        | Not defined                                                                                                                             |
| 002 | [Medication Treatment Tracking](002-medication-treatment-tracking/spec.md)   | in progress                      | Treatments, schedule and confirmation; push pending                                                                                     |
| 003 | [Countdown Activities](003-countdown-activities/spec.md)                     | under validation                 | Implemented in babybuddy-test; actual Android push delivery pending                                                                     |
| 004 | [Medication Calendar and Events](004-medication-calendar/spec.md)            | in progress                      | Monthly calendar and confirmation; other views pending                                                                                  |
| 005 | [Nuxt Dashboard and Local Sandbox](005-nuxt-dashboard-local-sandbox/spec.md) | completed                        | Current delivery: frontend and local data copy                                                                                          |
| 006 | [K3s Test Environment](006-k3s-test-environment/spec.md)                     | completed                        | Test execution on Jatobá                                                                                                                |
| 007 | [Activity Timelines](007-activity-timelines/spec.md)                         | specified — review pending       | Foundation implemented; visual reference and complete translation pending                                                               |
| 008 | [Sidebar Navigation](008-sidebar-navigation/spec.md)                         | in progress                      | Integrated with migration 009                                                                                                           |
| 009 | [Nuxt Workspace Migration](009-nuxt-workspace-migration/spec.md)             | in progress                      | Current focus: Nuxt workflows, except reports (deferred)                                                                                |
| 010 | [Container Release](010-container-release/spec.md)                           | completed                        | Distroless release 1.0.3 published to GHCR                                                                                              |
| 011 | [Distroless Nginx Runtime](011-distroless-nginx-runtime/spec.md)             | published 1.0.4                  | Nginx restored in distroless, HTTPS from 10.0.0.0/8 proxies, 21 tests and HTTP checks on the published image; public deployment pending |
| 012 | [Stable Countdown Sync](012-stable-countdown-sync/spec.md)                   | published 1.0.6                  | Preserve countdowns and controls during synchronization without changing the runtime                                                    |
| 013 | [Tag Categories](013-tag-categories/spec.md)                                 | implemented locally              | Configurable categories and form selection; deployment pending                                                                          |
| 014 | [Note Attachments](014-note-attachments/spec.md)                             | implemented locally              | Multiple private files and photos per note; deployment pending                                                                          |
| 015 | [Release Deploy Webhook](015-release-deploy-webhook/spec.md)                 | implemented; publication pending | Version/latest tags and HTTPS deployment through the prod environment                                                                   |
| 016 | [Local CI Regression](016-local-ci-regression/spec.md)                       | completed locally                | Local validation and CI regression fixes for PR 1202                                                                                    |

| 017 | [Nuxt Reports](017-nuxt-reports/spec.md) | implemented locally | Modern report workspace, 23 reports, accessible charts, theme support and read-only Ninja API |

| 018 | [Breast Side Tracking](018-breast-side-tracking/spec.md) | implemented — locally verified | Last breast used, pumping amounts per side; unit and migration checks passed |

Use priorities only when defined in the project context. Ideas without an agreed
scope may be recorded as `draft`, with explicit open questions.

| 019 | [Growth and Care Insights](019-growth-and-care-insights/spec.md) | completed locally | WHO curves, calculated BMI, care reports, canonical units and explicit legacy conversion |

| 020 | [Activity Card Recency](020-activity-card-recency/spec.md) | completed locally | Activity recency colors and child-profile intervals, including daily diaper targets |

| 022 | [Custom Activities](022-custom-activities/spec.md) | in progress — web increment | Web catalog, editable areas, reusable activities and start/finish delivered locally; Android pending |

| 021 | [Data-driven Reports](021-data-driven-reports/spec.md) | completed locally | Native charts, treatment-linked medication history, child growth reference and local API refresh |

| 023 | [Incident Tracking](023-incident-tracking/spec.md) | completed locally | Situations, incident records, intensity and history; validated locally |

| 024 | [Incident and Activity Reports](024-incident-and-activity-reports/spec.md) | completed — Jatobá preview | Daily incident counts and completed custom activity counts/duration |

| 025 | [Overview Care Summary](025-overview-care-summary/spec.md) | completed — Jatobá preview | New daily summaries and collapsible upcoming care panels |

| 026 | [Bath and Diaper Care](026-bath-and-diaper-care/spec.md) | completed — Jatobá preview | Point-in-time baths and optional diaper rash cream tracking |

| 027 | [Selected Child Form Context](027-selected-child-form-context/spec.md) | completed — Jatobá preview | Reuse header child selection across forms |

| 028 | [Narrative PDF Reports](028-narrative-pdf-reports/spec.md) | completed | Background infographic PDFs with Celery and Valkey |

| 029 | [BMI Measurement Window](029-bmi-measurement-window/spec.md) | completed locally | Symmetric five-day calculated BMI projection; no persisted estimates |

| 030 | [Developmental Milestone Catalog](030-developmental-milestone-catalog/spec.md) | completed — documentation only | Initial table: 58 entries from Brazil, WHO, CDC, UNICEF and Australia; English and proposed pt-BR translations |

| 031 | [Developmental Milestone Tracking](031-developmental-milestone-tracking/spec.md) | completed locally | Per-child three-month calendar window, overdue highlights and dated achievements; unit coverage and isolated browser validation passed |

| 032 | [Custom Developmental Milestones](032-custom-developmental-milestones/spec.md) | completed locally | New milestone form and earlier observations, atomic creation and per-child achievements |

| 033 | [Milestone Overview Reports](033-milestone-overview-reports/spec.md) | completed locally; Android APK available | Overview in web/Android, achievement history and PDF with dates and sources |

| 034 | [Login Language Selection](034-login-language-selection/spec.md) | completed locally | Language selection before authentication |
| 035 | [Feeding Measurement Units](035-feeding-measurement-units/spec.md) | completed locally | Profile preferences, litres/grams storage and combined input |
| 036 | [Food Catalog](036-food-catalog/spec.md) | completed locally | Reusable foods with individual quantities and units |
| 037 | [Activity Card Details](037-activity-card-details/spec.md) | completed locally | Latest record per activity and individual child selection |
| 038 | [Curl Release Webhook](038-curl-release-webhook/spec.md) | completed | Tested curl deploy trigger and production release |
| 039 | [Care Reporting Summary](039-care-reporting-summary/spec.md) | in progress: mobile visual verification pending | Shared food statistics, preference highlights and PDF tables |
| 040 | [BMI WHO Reference](040-bmi-who-reference/spec.md) | completed locally | WHO percentile curves in the BMI report |

| 041 | [Skip Medication Dose](041-skip-medication-dose/spec.md) | completed locally | Explicit not-given outcome, Android action and calendar status |
| 042 | [Connected Apps](042-connected-apps/spec.md) | shipped in 3.1.0 | Multiple connections per user with independent credentials, token copy and compatible QR pairing |
| 043 | [Mobile App Pairing](043-mobile-app-pairing/spec.md) | shipped in 3.1.0 | QR/token exchange into revocable app sessions for Flutter |
| 047 | [System Release](047-system-release/spec.md) | in progress | Publish the complete server and mobile application, version 3.1.0 |
| 044 | [Audit Trail](044-audit-trail/spec.md) | shipped in 3.1.0 | Data changes and access events with administrator-only history |
| 045 | [English User Documentation](045-english-user-documentation/spec.md) | completed locally | Current web/app guide, fresh screenshots, units compatibility and changelog |

- [046 — Care Event Stream](046-care-event-stream/spec.md): SSE autenticado de invalidação para widgets; cliente relê REST.
  | 048 | [Growth and Feeding Analysis](048-growth-and-feeding-analysis/spec.md) | published 3.1.2; visual checks pending | Shared growth changes, projections and recent breastfeeding percentile on web, Android and PDF |

- [049 — Care Infographics and WHO Reference](049-care-infographics-and-who-reference/spec.md): released 3.1.4; device verification unavailable.

- [050 — Diaper Inventory and Forecast](050-diaper-inventory-and-forecast/spec.md): implemented locally; deployment and device validation pending.

- [051 — BMI Care Infographics](051-bmi-care-infographics/spec.md): released; server3.1.6 / Android3.1.5.

- [054 — App Updates](054-app-updates/spec.md): in progress.

- [055 — Early Diaper Forecast](055-early-diaper-forecast/spec.md): média de até7dias,
  disponível desde a primeira troca e independente do tamanho; validada no Docker
  Jatobá, implantação pendente.

- [056 — Simultaneous Pumping](056-simultaneous-pumping/spec.md): implementado e validado em Docker; extração opcional vinculada à mamada. Implantação e teste físico Android pendentes.

- [057 — Offline Care Synchronization](057-offline-care-sync/spec.md): sincronização idempotente e horários preservados; validação automatizada concluída. Publicação autorizada em 05/12/2026.

- [058 — Diaper Size Forecast and Rash](058-diaper-size-forecast-and-rash/spec.md): médias de peso por tamanho e assadura opcional; peso estimado na área de Peso. API 3.5.3 implantada e Android 3.6.2+50 publicado no atualizador; validação física pendente.

- [061 — PDF Feeding Infographics](061-pdf-feeding-infographics/spec.md): implementado e validado no Jatobá; peito mais usado, tempo por lado, durações legíveis, quantidades identificadas e intercorrências completas no PDF.

- [060 — Diaper Brand Weight Limits](060-diaper-brand-weight-limits/spec.md): marca e limites por criança no perfil, referência personalizada na previsão; implementação local e validação automatizada, sem publicação.

- [062 — Gentle Care PDF Themes](062-gentle-care-pdf-themes/spec.md): temas atual/azul/rosa na API e Nuxt, até 365 dias e relógio de sono de 24 horas com médias dos últimos 90 dias; validado no Jatobá e publicado na API 3.7.0; catálogo autenticado confirmado em produção.

- [063 — Token Authenticated MCP Server](063-token-authenticated-mcp-server/spec.md) — consultas MCP com token verificadas em produção.

- [064 — ChatGPT MCP Authorization](064-chatgpt-mcp-authorization/spec.md) — OAuth com consentimento para o MCP.

- [064 — Reusable Diapers](064-reusable-diapers/spec.md): suporte à fralda ecológica no servidor, sem consumir estoque de descartáveis; API 3.8.3 publicada, testes completos aprovados.

- [065 — Recurring Activities](065-recurring-activities/spec.md) — agenda semanal por atividade personalizada e criança implementada localmente na web e API.
- [066 — Activity Checklists](066-activity-checklists/spec.md) — listas de tarefas por realização de atividade personalizada.

- [067 — Login Android Download](067-login-android-download/spec.md) — download sem login do APK publicado mais recente.
- [068 — Activity Editor Schedule](068-activity-editor-schedule/spec.md)
