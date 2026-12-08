# 027 — Tasks

- [x] Inspeção clássica no navegador: troca de fralda, criança/horário, opções diretas,
      cores, quantidade, pomada, notas/tags avançadas. Antes da mudança Nuxt, formulário
      de banho repetia criança selecionada no cabeçalho. Remoção pedida explicitamente.
- [x] Implementar contexto compartilhado sem modificar contratos/API/Android.
- [x] Testes e cobertura >=95%, typecheck, revisão visual.
- [x] Publicar preview Jatobá preservando banco e configuração.

## Validation — 2026-11-30

182 testes frontend passaram. Cobertura unitária medida incluindo todos os três
componentes alterados: DataForm 100%, RecordEditor 98.66%, WorkspaceShell 96.77%;
conjunto 204/207 linhas (98.55%). Dependências HTTP simuladas nos testes.

```sh
uv run npm --prefix frontend run test:coverage -- --coverage.include='app/components/workspace/DataForm.vue' --coverage.include='app/components/workspace/RecordEditor.vue' --coverage.include='app/components/workspace/WorkspaceShell.vue' --coverage.reportsDirectory=coverage/child-context
uv run npm --prefix frontend run typecheck
uv run coverage run --rcfile=.coveragerc.custom-activities --data-file=data/.coverage.child-context --source=dashboard.workspace.i18n -m django test api_v2.tests.test_overview_summary_unit --settings=babybuddy.settings.test
uv run coverage report --rcfile=.coveragerc.custom-activities --data-file=data/.coverage.child-context
```

Node 24 no PATH. Typecheck aprovado. Catálogo i18n: 5 testes aprovados,
3/3 linhas (100%). Catálogo pt_BR compilado com sucesso.

Revisão visual local com dados sintéticos: banho novo no desktop claro, troca de
fralda no desktop claro e banho mobile 390×844 escuro. Campo criança ausente;
selecionar Todas as crianças impede salvar quando obrigatório; trocar seleção
preserva observações. Banho sintético salvo e associado à criança do cabeçalho.
Opções diretas da troca de fralda preservadas. Não houve alteração de tokens de tema.
Evidência: [Bath mobile dark](evidence/bath-mobile-dark.png).

Imagem babybuddy-custom-preview:20261130-child-context construída e publicada em
http://192.168.10.1:18767/. Health HTTP 200 com status ok. Snapshot SQLite antes da
atualização: /config/data/before-child-context.sqlite3. Integridade SQLite aprovada;
comparação das 36 tabelas existentes confirmou preservação dos dados (last_login
excluído da comparação). Container anterior parado mantido para rollback.
Nenhuma migração de banco ou novo APK necessário nesta melhoria exclusivamente web.
