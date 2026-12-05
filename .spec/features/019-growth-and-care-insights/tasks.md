# 019 — Tasks

- [x] Inspecionar implementação anterior e requisitos das sete issues.
- [x] Comparar no navegador formulários clássicos de peso, altura e perímetro: criança
      em botões, medida/data, notas/tags avançadas, tags recentes e envio direto.
- [x] Obter tabelas oficiais OMS de perímetro cefálico.
- [x] Implementar e validar sete melhorias.
- [x] Medir cobertura unitária, executar regressões e build.
- [x] Verificar telas Nuxt em desktop/mobile e temas claro/escuro.

## Profile-only unit selection — user clarification

- [x] Unidade selecionada somente no perfil; sufixo à direita do input no clássico
      e Nuxt. Unidade oculta acompanha o valor e preserva a interpretação de formulários
      abertos antes de uma mudança de preferência. Detalhes exibem a unidade.
- [x] 45 testes unitários aprovados, 140/141 linhas (99,29%) no escopo
      core.measurement_forms + dashboard.workspace.form_projection:
      `uv run coverage run --rcfile=.coveragerc.profile-units -m django test api_v2.tests.test_profile_unit_labels_unit api_v2.tests.test_measurement_units_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit --settings=babybuddy.settings.test --noinput`.
- [x] Frontend: testes de sufixo, acessibilidade, disabled/erro e envio dos metadados
      ocultos em profileUnitLabels.test.ts; suite de 115 testes aprovada, escopo dos
      componentes compartilhados registrado na feature 018. Typecheck/build aprovados.
- [x] Peso Nuxt inspecionado em viewport estreito nos temas claro e escuro: 4000 g,
      sem seletor. Clássico comparado antes e depois. Sem alterações de tokens globais.

Validação final na árvore compartilhada: 94 testes aprovados em SQLite via
`uv run python manage.py test core.tests.test_breast_side_integration core.tests.tests_forms api_v2.tests.test_workspace_integration --settings=babybuddy.settings.test --noinput`.
`git -c core.whitespace=cr-at-eol diff --check` aprovado.

## Final verification — 2026-11-30

- Unitários: `uv run coverage run --rcfile=.coveragerc.insights manage.py test --pattern='test*unit.py' --settings=babybuddy.settings.test --noinput`: **178 testes aprovados**. `uv run coverage report --rcfile=.coveragerc.insights`: **377/377 linhas, 100%**, incluindo todos os módulos novos de relatórios, conversões, importação, formulários, apresentação, serializers e comando. Dados em `data/.coverage.insights`.
- Linhas executáveis adicionadas/alteradas dos arquivos compartilhados: **183/183 (100%)**, interseção do diff sem diferenças de CRLF com coverage JSON. Escopo: modelos/forms/admin/timeline, serializers, projeção/listagens e gráficos legados; integração excluída da cobertura.
- Regressão separada: `uv run manage.py test api_v2.tests.test_reports_integration api_v2.tests.test_workspace_integration api.tests reports.tests core.tests --settings=babybuddy.settings.test --noinput`: **471 testes aprovados**. Inclui persistência canônica, permissões, compatibilidade DRF, múltiplas pesagens e conversão idempotente.
- Frontend: `uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run test:coverage` (diretório frontend): **116 testes, 16 arquivos**, **99,37%** (1586/1596 linhas). measurementUnits, DataForm, ReportsWorkspace e reports.ts: 100%; ReportChart: 98,71%. Typecheck e build aprovados. Build final em cópia isolada para preservar o servidor de desenvolvimento; aviso de bundle grande permanece (cliente 1,92 MB, gzip ~617,5 kB).
- `uv run manage.py makemigrations core --check --dry-run --settings=babybuddy.settings.test`: sem alterações pendentes em core. A verificação global inclui diferenças preexistentes de choices dinâmicas de configurações, não incorporadas nesta feature.
- `git -c core.whitespace=cr-at-eol diff --check`: aprovado.
- Cópia isolada de SQLite: 46 medidas antigas preservadas integralmente após migração, sem unidade/horário inventado. Conversor: prévia, snapshot exclusivo, aplicação e segunda execução sem alterações. Nenhuma migração/conversão em produção.
- Perfil testado com in/lb/°F; formulário de temperatura 98,6 °F confirmado no banco como 310,15 K e exibido novamente como 98,6 °F. Detalhes ocultam metadados técnicos; formulários mantêm sufixo e atalhos clássicos.
- Comparação clássica: peso, altura, perímetro e temperatura, incluindo criança em botões, data/hora, campos avançados, tags e salvar. Nuxt: peso com horário opcional e lb, altura em in, temperatura em °F; perfil e detalhes verificados. Peso estreito claro/escuro também registrado acima.
- Relatórios inspecionados: peso, altura, perímetro, IMC, volumes por ocorrência, tempo diário de extração e temperatura; capturas desktop/mobile claro/escuro em `data/insights-preview/`. Curvas desligadas/meninos/meninas, legendas, eixos com unidades, datas pt-BR e tabela de dados exercitados. Inspeção visual detalhada incluiu crescimento desktop, peso mobile, alimentação mobile escuro e extração mobile claro. Não houve alteração de tokens globais nem alegação de reverificação do tema de toda a aplicação.
- Documentação de uso e conversão: `docs/user-guide/measurement-units.md`.
- Entrega local; sem commit, publicação ou deploy.
