# 025 — Tasks

- [x] Inspecionar Visão geral antes da alteração: eventos vazios e quatro doses; ações Dei agora/Já dei antes; evento esticado até a altura da lista de doses.
- [x] Implementar resumo completo por dia/criança com permissões explícitas.
- [x] Implementar painel compartilhado recolhível, traduções e alturas independentes.
- [x] Validar testes, cobertura, integração, typecheck, build e navegador.
- [x] Publicar no Jatobá preservando volume, registros e credenciais.

## Unit evidence — 2026-11-30

Backend: 5 testes unitários, **50/50 linhas (100%) e branches 100%**; módulos novos
inteiros e catálogo de mensagens. Mocks nos limites de ORM e conta; cálculo real de
sobreposição, incluindo hora repetida em DST. Resumo usa consultas completas e não
os 500 registros recentes. Contrato rejeita data inválida e limite superior não representável.

```sh
uv run coverage run --rcfile=.coveragerc.custom-activities --data-file=data/.coverage.overview-summary --source=dashboard.activity_summary,api_v2.activity_summary,dashboard.workspace.i18n -m django test api_v2.tests.test_overview_summary_unit --settings=babybuddy.settings.test
uv run coverage report --rcfile=.coveragerc.custom-activities --data-file=data/.coverage.overview-summary
```

Frontend: **158 testes aprovados**, **59/59 linhas (100%)**, branches 95,71%,
no escopo completo dos quatro componentes novos/modificados. Rede simulada; testes
verificam troca de criança/dia, erro/retry, autorização omitindo cards, recolhimento
independente, aria-expanded/controls, preservação do DOM e estado após refresh.

```sh
uv run npm --prefix frontend run test:coverage -- --coverage.include='app/components/workspace/DailyActivitySummary.vue' --coverage.include='app/components/workspace/CollapsibleCarePanel.vue' --coverage.include='app/components/workspace/UpcomingCare.vue' --coverage.include='app/components/workspace/CareOverview.vue' --coverage.reportsDirectory=coverage/overview-summary
uv run npm --prefix frontend run typecheck
```

Node 24.22.3 no PATH; typecheck aprovado. Build Nuxt em Docker/Jatobá aprovado.
Black e diff whitespace dos arquivos alterados passaram. Não é cobertura global.

## Integration

**7 testes aprovados**, SQLite descartável, separados da cobertura unitária:

```sh
DATABASE_URL=sqlite:///:memory: uv run python manage.py test api_v2.tests.test_overview_summary_integration api_v2.tests.test_routing --settings=babybuddy.settings.test --noinput
```

Inclui sessão, permissões por recurso, criança inexistente, múltiplas crianças,
intervalo que cruza meia-noite, atividades em andamento, datas e rotas legadas.

## Browser evidence

- Referência: Visão geral existente inspecionada no Jatobá antes da alteração.
  Não há equivalente clássico para os novos cards de resumo; nenhuma migração de
  formulário clássico foi realizada. Ações de dose existentes mantidas.
- Local com dados sintéticos: desktop escuro com 1 intercorrência e 2 atividades
  concluídas; resumo mostra tempo real e zero em andamento. Links para histórico
  e relatórios. Cards de eventos/doses expandidos e recolhidos separadamente.
- Mobile 390×844 claro: resumos empilhados, rótulos, zero registros ao mudar o dia,
  duração zerada e controles acessíveis. Viewport temporário restaurado.
- Evidências: [desktop](evidence/desktop-summary-dark.jpg),
  [mobile](evidence/mobile-summary-light.jpg), ambas com dados sintéticos.
- Jatobá após deploy: sessão existente retomada, nova área de resumo carregada;
  lista real de quatro doses visível antes de recolher. Ao recolher ambos, listas
  somem e cabeçalhos mantêm contagens 0 e 4. Nenhuma dose confirmada no teste.
- Não houve auditoria visual de todas as telas/estados/idiomas; tokens globais intactos.

## Deployment and limits

Imagem `babybuddy-custom-preview:20261130-overview-summary`, porta LAN 18767;
mesmo volume `maria-config`. Backup online `/config/data/before-overview-summary.sqlite3`
com integrity_check ok. Comparação pré/pós confirmou conteúdo de 33 tabelas de
cuidados, atividades, tratamentos e usuários (last_login excluído); senha preservada.
Container anterior parado `babybuddy-custom-preview-before-summary`, restart desativado.
Build log remoto `~/builds/babybuddy-custom-preview-20261130/build-overview-summary.log`.

Estado de recolhimento dura enquanto UpcomingCare está montado, inclusive atualização
automática e troca de dados. Não é preferência persistida após recarregar/navegar.
Atividades concluídas são contadas pela data de início; duração é a parcela concluída
no dia escolhido; em andamento é a quantidade atual, independente do dia escolhido.
Nenhuma migração de banco foi necessária.
