# Features

As features abaixo registram o planejamento, a execução e a validação das melhorias.

Cada feature terá uma subpasta própria, com nome no formato `NNN-english-feature-name`.
Começar por `001` e usar nomes em inglês, em minúsculas e separados por hífens,
por exemplo `001-feeding-reminders`. Esse exemplo não é uma feature já planejada.
O título da feature também deve estar em inglês; a descrição pode ser em português
brasileiro. O código-fonte deve seguir as convenções do [AGENTS.md](../../AGENTS.md).

Copiar a pasta `_template` ao iniciar um planejamento:

```text
.spec/features/
├── README.md
└── _template/
    ├── spec.md
    ├── plan.md
    └── tasks.md
```

- [spec.md](_template/spec.md): problema, requisitos, critérios de aceite e decisões.
- [plan.md](_template/plan.md): solução técnica, impactos e estratégia de validação.
- [tasks.md](_template/tasks.md): etapas de execução e evidências de conclusão.

`_template` é apenas a estrutura reutilizável; não representa uma feature planejada.
Ao criar uma feature, adicionar abaixo um link para seu `spec.md`.

| ID | Feature / especificação | Estado | Prioridade |
| --- | --- | --- | --- |
| 001 | [Ninja API Foundation](001-ninja-api-foundation/spec.md) | concluída | Não definida |
| 002 | [Medication Treatment Tracking](002-medication-treatment-tracking/spec.md) | em implementação | Tratamentos, agenda e confirmação; push pendente |
| 003 | [Countdown Activities](003-countdown-activities/spec.md) | em validação | Implementada em babybuddy-test; push real no Android pendente |
| 004 | [Medication Calendar and Events](004-medication-calendar/spec.md) | em implementação | Calendário mensal e confirmação; demais visões pendentes |
| 005 | [Nuxt Dashboard and Local Sandbox](005-nuxt-dashboard-local-sandbox/spec.md) | concluída | Entrega atual: frontend e cópia local dos dados |
| 006 | [K3s Test Environment](006-k3s-test-environment/spec.md) | concluída | Execução dos testes no Jatobá |
| 007 | [Activity Timelines](007-activity-timelines/spec.md) | especificada — revisão pendente | Base implementada; referência visual e tradução integral pendentes |
| 008 | [Sidebar Navigation](008-sidebar-navigation/spec.md) | em implementação | Integrada à migração 009 |
| 009 | [Nuxt Workspace Migration](009-nuxt-workspace-migration/spec.md) | em implementação | Foco atual: fluxos no Nuxt, exceto relatórios (adiados) |
| 010 | [Container Release](010-container-release/spec.md) | concluída | Release 1.0.3 distroless publicada no GHCR |
| 011 | [Distroless Nginx Runtime](011-distroless-nginx-runtime/spec.md) | publicada 1.0.4 | Nginx restaurado no distroless, HTTPS de proxies 10.0.0.0/8, 21 testes e HTTP na imagem publicada; implantação pública pendente |

Usar prioridades somente quando definidas no contexto do projeto. Ideias ainda
sem escopo podem ser registradas como `rascunho`, com as dúvidas explícitas.

| 012 | [Stable Countdown Sync](012-stable-countdown-sync/spec.md) | publicada 1.0.6 | Preservar contagens e controles durante sincronização, sem mudar o runtime |

| 013 | [Tag Categories](013-tag-categories/spec.md) | implementada localmente | Categorias cadastráveis e seleção dos formulários; implantação pendente |

| 014 | [Note Attachments](014-note-attachments/spec.md) | implementada localmente | Múltiplos arquivos e fotos privados por nota; implantação pendente |

| 015 | [Release Deploy Webhook](015-release-deploy-webhook/spec.md) | implementada; publicação pendente | Tags versão/latest e deploy HTTPS pelo ambiente prod |
