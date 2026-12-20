# Activity Editor Schedule

- [x] No Chromium do Jatobá, o painel clássico autenticado não apresentou fluxo equivalente de atividades personalizadas. Sem alteração na interface clássica.
- [x] Nuxt conectado ao Django isolado no Jatobá. Conferidos formulário vazio e preenchido, três tarefas, detalhes expansíveis, seleção de segunda e sexta às 08h, temas claro e escuro em celular e desktop. O seletor de tema cobria a ação de salvar. Após ajuste, teste de clique no centro de Salvar e largura sem rolagem horizontal em 360, 390 e 1100 px. Repetição ativada por teclado. POST de definição e agenda com HTTP 200.
- [x] 25 testes de componentes aprovados, 98,22% de cobertura de linhas no escopo alterado. Comando no frontend em Bash no Podman do Jatobá, seguido por `uv run --frozen npm run typecheck` sem erros.

```sh
uv run --frozen npx vitest run --coverage --coverage.include="app/components/custom-activities/ActivityFieldsEditor.vue" --coverage.include="app/components/custom-activities/Weekly*.vue" --coverage.include="app/components/custom-activities/weeklyDay.ts" --coverage.include="app/components/custom-activities/ActivityCatalogEditor.vue" --coverage.include="app/components/workspace/CustomActivitiesWorkspace.vue" tests/customActivities.test.ts tests/weeklyActivity.test.ts
```
