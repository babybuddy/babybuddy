# 050 — Tasks

- [x] Inspecionar modelos, APIs, notificações, specs e formulário clássico.
- [x] Definir método descritivo e critérios internos; incorporar as correções do usuário.
- [x] Modelos/migrações, serviços, integração de baixas/restornos e histórico.
- [x] API Ninja, permissões, CSRF, validação estrita e previsão por tamanho atual.
- [x] Interface Nuxt na lista/formulário de trocas e perfil, traduções pt/pt_BR.
- [x] Alertas persistentes compartilhados, outbox Web Push e Android feature044.
- [x] Testes unitários >=95%, integração SQLite e regressões.
- [x] Verificação visual e documentação de uso.
- [ ] Entrega Web Push em dispositivo inscrito e Android físico, incluindo Doze/reboot.
- [x] Migrações e testes concorrentes em PostgreSQL 18 isolado.
- [ ] Implantação em ambiente familiar/produção (não realizada).

## Backend validation

Comandos executados na raiz, usando uv:

```sh
uv run coverage run --rcfile=.coveragerc.diaper-inventory manage.py test core.tests.test_diaper_inventory_unit notifications.tests.test_unit countdowns.tests.test_unit --settings=babybuddy.settings.test --noinput
uv run coverage report --rcfile=.coveragerc.diaper-inventory
uv run coverage json --rcfile=.coveragerc.diaper-inventory -o data/diaper-inventory-unit-coverage.json
uv run manage.py test core.tests.test_diaper_inventory_integration api_v2.tests.test_bath_care_integration api_v2.tests.test_workspace_integration api_v2.tests.test_care_events_integration notifications.tests.test_integration --settings=babybuddy.settings.test --noinput
uv run manage.py makemigrations --check --dry-run --settings=babybuddy.settings.test
uv run manage.py compilemessages -l pt -l pt_BR --settings=babybuddy.settings.test
```

34 testes unitários aprovados. Escopo medido explicitamente na configuração:
catálogo/previsão, modelos, serviços, integração de save/delete, API, migrações,
alertas e serviços/modelos de notificações e worker. **459/460 linhas = 99,78%**;
todos os módulos novos com 100%. ORM, relógio, transações, rede e usuários falsos
nos unitários; nenhuma integração usada para atingir o limiar.

Wiring adicional medido com `coverage run --source=core.models,core.apps,api_v2.api,dashboard.workspace.i18n`
usando a mesma configuração e `core.tests.test_diaper_inventory_unit`: 19 testes,
8/8 linhas executáveis alteradas cobertas (100%). Dicionário de mensagens e registro
OpenAPI conferidos por teste. Evidências ignoradas pelo Git em
`data/diaper-inventory-wiring-coverage.json` e `data/diaper-inventory-wiring-changed-lines.json`.
`.coveragerc.unit` ampliada; isto não comprova cobertura global do repositório.

32 integrações/regressões aprovadas, separadas: saldo atual, restorno ao tamanho
original, troca de criança, edição sem duplicação, exclusão QuerySet/cascata,
segunda exclusão com instância desatualizada, rollback, estoque negativo,
permissões, CSRF, inteiros estritos e ciclo de alertas. Migrações sem divergências.
SQLite e PostgreSQL 18 foram validados. No PostgreSQL descartável, a suíte
`core.tests.test_diaper_inventory_integration` passou com 15 testes, incluindo
conexões concorrentes para adições, baixas e exclusão simultânea do mesmo registro.
Comando: `DATABASE_URL=<isolated-test-database> uv run manage.py test core.tests.test_diaper_inventory_integration --settings=babybuddy.settings.test --noinput`.
Resultado: 15 testes em 33,473s, OK. Log local em
`/tmp/babybuddy-diaper-preview/postgres-tests.log`; nenhum banco familiar utilizado.

## Frontend validation

Comandos na pasta frontend, sempre prefixados por
`uv run npm exec --yes --package=node@24 --package=npm@11 --`:

- `npm run test -- --coverage --coverage.include=app/components/workspace/DiaperInventory.vue --coverage.include=app/components/workspace/RecordEditor.vue --coverage.include=app/components/workspace/RecordList.vue --coverage.include=app/components/workspace/PushPreferences.vue --coverage.include=public/countdown-sw.js`:
  40 arquivos, 241 testes aprovados; 99,45% das linhas no escopo medido.
- Após ajustes finais de formatação/data/texto: 55 testes pertinentes aprovados,
  96,61% no mesmo escopo incluindo os componentes legados completos. Painel novo
  e service worker permanecem totalmente cobertos. A suíte menor não cobre todos
  os ramos antigos de RecordEditor; a suíte completa anterior cobre 98,78% dele.
- `npm run typecheck` e `npm run build`: aprovados.

## Browser evidence — isolated data only

2026-12-04: navegador com SQLite temporário em `/tmp/babybuddy-diaper-preview/`,
backend 8002 e Nuxt 3002. Banco familiar e serviços remotos não modificados.

Clássico `/changes/` e `/changes/add/`: criança, horário, botões Molhado/Sólido,
cores diretas, quantidade, pomada Sim/Não (Não selecionado), notas/etiquetas
avançadas e Enviar. Comparação feita antes de alterar a tela Nuxt.

Nuxt: lista, formulário novo e detalhe de troca, desktop e viewport 390×844,
temas claro/escuro. Estados sem configuração, sem previsão, esgotado, baixo e
reposto conferidos. Valores/contraste/ícone/agrupamento e ações preservados.
Configurar P; adicionar 24 P produziu média8/dia e autonomia3dias. Adicionar80 M
manteve P24 e alerta. Registrar troca produziu P23 e2,9dias; adicionar24 P produziu
P47 e5,9dias, retirando o alerta. A previsão mostra data localizada sem detalhes
de amostragem. Histórico de tamanho e formulários de ajuste inspecionados.
Erro/retry e permissões exercitados em testes, não simulados no navegador.
Não foram alterados tokens globais de tema; não se afirma revisão visual global.

## Android and delivery

Fontes e evidências na feature044 do repositório irmão. Docker Jatobá: suíte
Flutter234 aprovada (58 cenários condicionais ignorados); depois14 testes
pertinentes aprovados, incluindo card de Alertas e remoção após resposta do
servidor, além de27 testes nativos. Dois módulos Dart novos com32/32 linhas
cobertas (100%). Análise sem problemas e APK debug ARM64 gerado. Testes de
widgets/Robolectric não comprovam entrega física ou validação do fluxo conectado.

Sem commit, push ou deploy por esta tarefa. Status: implementação local concluída;
validações de dispositivo/serviço externo explicitamente pendentes.
