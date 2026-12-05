# 008 — Sidebar Navigation

- Status: in progress, integrated with feature 009.
- Created on: 2026-11-29.
- Reference: master, 1638cfb02e2681c5a0c2f24fdf8d20048fda995a, with local changes.

References: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and goal

The Nuxt sidebar contains only Overview, Activity history, Medications
and Children. Measurements, Activities and Timers were left in the classic interface.
Organize care menus between the overview and the final history/children links
as part of the evolution toward the new frontend.

## Defined order

| Position | Code name        | Portuguese label        |
| -------- | ---------------- | ----------------------- |
| 1        | Overview         | Visão geral             |
| 2        | Calendar         | Calendário              |
| 3        | Measurements     | Medidas                 |
| 4        | Activities       | Atividades              |
| 5        | Timers           | Timers                  |
| 6        | Medications      | Medicações              |
| 7        | Activity history | Histórico de atividades |
| 8        | Children         | Crianças                |

Overview opens the list, followed by Calendar. Measurements, Activities, Timers
and Medications form the care section. Activity history and Children close the
list, in that order. “Last” means item order, without requiring placement fixed
to the bottom of the screen. Medications is its own menu, not just an item under Activities.

## Scope and requirements

- The initial stage was documentation only; implementation was subsequently authorized in feature 009.
- Implementation must include relevant menus/submenus using reusable components
  and a shared navigation definition.
- Keep the same relative order on desktop and in the mobile menu.
- Respect existing read/create permissions. Do not show unauthorized actions
  or empty expandable groups after filtering permissions.
- Identify the active item and allow keyboard expansion with an accessible state.
  Diaper changes reuse the existing dedicated icon.
- Use Django translations and shared styles, with complete theme support
  according to AGENTS.md.
- All menu/submenu labels, actions, tooltips and accessible text must come from
  the translation system. English sources and Django catalogs, without hard-coded
  Portuguese in components; respect the active language on desktop and mobile.
- The direction is to bring flows to Nuxt. A sidebar item does not mean its form
  has already been migrated: document each destination's actual status.
- This spec does not expand treatments, calendars or countdowns from features
  002/003/004. Check destinations and submenus before implementation, without
  adding functionality in this stage.

## Initial inspection and sources

- `frontend/app/components/CareDashboard.vue`: four current sidebar entries.
- `babybuddy/templates/babybuddy/nav-dropdown.html`: classic measurement and
  activity groups with permissions; medication is under activities.
- `core/templates/core/timer_nav.html`: timer viewing, starting and shortcuts.

These sources guide the inventory; they do not authorize automatically copying
all behaviors into the new sidebar.

## Acceptance criteria

- [ ] The order matches the table for a user with access to every item.
- [ ] Medications appears as its own menu in the care section.
- [ ] Desktop and mobile share the navigation definition and components.
- [ ] Permissions, empty groups, active item and keyboard expansion are verified.
- [ ] Text, icons and states are readable in all available themes.
- [ ] Menus, submenus and accessible text are verified in pt-BR and English.
- [ ] Destinations work and each flow's migration status is documented.
- [ ] Unit tests pass with >=95% line coverage of changed code;
      visual inspection is recorded separately in tasks.md.

## Outcome of this stage

Order implemented in WorkspaceSidebar/WorkspaceShell and the Ninja catalog from 009.
Validation and limitations recorded in [tasks.md](tasks.md); do not confuse navigation
with delivery of treatments/calendars or all planned flows.
