# 022 — Custom Activities Tasks

Referências: [especificação](spec.md), [plano técnico](plan.md) e
[guia de uso](../../../docs/user-guide/custom-activities.md).
Status: **in progress**. Incremento web entregue localmente em 2026-11-30.

## Delivered

- [x] Planejar catálogo reutilizável, categorias e áreas próprias de desenvolvimento.
- [x] Implementar domínio, modelos, revisões e migração aditiva.
- [x] Conectar normalização, validação e snapshots aos serviços transacionais.
- [x] Implementar API Ninja, sessão/CSRF, permissões e conflitos de versão.
- [x] Implementar criação/edição/arquivamento de categorias, áreas e atividades Nuxt.
- [x] Implementar ficha, metadados opcionais e editor visual/prévia dos campos.
- [x] Implementar início/finalização, retry idempotente, recuperação e histórico próprio.
- [x] Localizar mensagens, reutilizar tokens semânticos e ícones compartilhados.
- [x] Validar unidades, integração, rotas legadas, typecheck e build.
- [x] Documentar comportamento, evidências e limites reais.

## Remaining scope

- [ ] Android: implementar plano 015 no repositório irmão; testar/build em Docker no Jatobá.
- [ ] Registro retroativo manual, edição/exclusão de realizações concluídas.
- [ ] Histórico geral/recência e filtros por período/faixa etária.
- [ ] Exportação/importação/webhooks (excluídos do incremento web atual).
- [ ] PostgreSQL e upgrade com cópias de volumes existentes.
- [ ] Curadoria de catálogo inicial, se desejada; nenhuma categoria global foi semeada.
- [ ] Publicação no servidor e aplicação de migrações no ambiente de uso.

## Unit validation — 2026-11-30

Backend, unidades isoladas com mocks em ORM/transações/relógio; domínio real:

```sh
uv run coverage run --rcfile=.coveragerc.custom-activities -m django test custom_activities.tests.test_domain custom_activities.tests.test_models custom_activities.tests.test_services api_v2.tests.test_custom_activities_unit api_v2.tests.test_workspace_unit --settings=babybuddy.settings.test
uv run coverage report --rcfile=.coveragerc.custom-activities
```

**54 testes aprovados; 403/403 linhas (100%), 99% combinado com branches**.
Escopo: domínio, serviços, modelos, migrações e router da feature, incluindo código
não executado. Integração não participa deste percentual. As alterações de capacidade
no workspace são exercitadas por sua suíte unitária; este número não é uma medição
de cobertura de todo o projeto. `.coveragerc.unit` inclui o app e exclui seus testes.

Frontend:

```sh
uv run npm --prefix frontend run test:coverage -- --coverage.include='app/lib/customActivities.ts' --coverage.include='app/components/custom-activities/*.vue' --coverage.include='app/components/workspace/CustomActivitiesWorkspace.vue' --coverage.include='app/components/workspace/WorkspaceShell.vue' --coverage.include='app/components/workspace/WorkspaceSidebar.vue' --coverage.include='app/components/ActivityIcon.vue' --coverage.include='app/lib/workspace.ts' --coverage.reportsDirectory=coverage/custom-activities
uv run npm --prefix frontend run typecheck
```

**151 testes aprovados; 365/369 linhas (98,91%)** no escopo explicitado acima;
cada arquivo medido >=95%. RecordCard 97,82%, Shell 96,61%, Sidebar 95,83%;
workspace customizado 100%. Relatório em
`frontend/coverage/custom-activities/coverage-summary.json`. Inclui comportamento
de componentes, permissões, erros, paginação, campos, recuperação e retries com
storage/rede/relógio simulados. Typecheck aprovado.

Node usado: v24.22.3, disponibilizado no PATH a partir de
`/home/jairomr/.npm/_npx/b38cf848b7a3cebc/node_modules/node/bin`.
Build aprovado com `uv run npm --prefix /tmp/babybuddy-custom-preview/frontend run build`,
cópia isolada do frontend para não interferir em outras sessões do workspace.

## Integration and static checks

```sh
DATABASE_URL=sqlite:///:memory: uv run python manage.py test custom_activities.tests.test_integration api_v2.tests.test_custom_activities_integration api_v2.tests.test_routing --settings=babybuddy.settings.test --noinput
uv run python manage.py makemigrations --check --dry-run --settings=babybuddy.settings.test
```

**15 testes de integração aprovados**, banco SQLite descartável. Incluem constraints,
snapshots históricos, rotas legadas, sessão/permissões, CSRF aceito/rejeitado,
UUID/retry, conflitos e arquivamento. Nenhuma migração adicional detectada.
Black nos arquivos Python da feature e verificação de whitespace aprovados.
Correção de regressão: decimal com expoente extremo retorna erro validado sem
estourar o contexto decimal global; caso coberto por teste unitário.

## Browser evidence

Ambiente isolado: Django `127.0.0.1:8015`, Nuxt `127.0.0.1:3015`, SQLite
`/tmp/babybuddy-custom-preview/db.sqlite3`, usuário e criança sintéticos.
Nenhum registro familiar foi consultado ou alterado neste teste.

- Referência clássica inspecionada: `/sleep/add/`, criança selecionada, início/fim,
  toggle direto de cochilo, notas/tags avançados e submit. Não existe formulário
  clássico equivalente ao novo catálogo; workflows nativos foram preservados.
- Catálogo desktop claro/escuro: filtros, criação, ficha e ação Iniciar.
- Cadastro real de categoria, área e atividade “Brincar com bola” com campo próprio.
- Primeiro fluxo completo: iniciar, finalizar, preencher Local=Sala e notas,
  salvar; histórico exibiu duração de 19 segundos e respostas persistidas.
- Segundo fluxo: reutilizar atividade, recarregar a página, recuperar o mesmo início
  e cronômetro crescente; finalizar; histórico exibiu realização independente de 2 minutos.
- Mobile 390×844: editor claro, escolhas diretas, campos e ações de salvar/cancelar;
  histórico escuro com duração e respostas. Largura de conteúdo/client 375px,
  sem overflow horizontal no editor inspecionado.
- Categorias/áreas e formulários desktop escuro; nome duplicado retornou erro
  traduzido e preservou rascunho. Corrigidos contraste da aba selecionada e rótulos
  genéricos sem tradução encontrados durante a inspeção.
- Evidências: [desktop dark](evidence/web-desktop-dark.jpg) e
  [mobile dark](evidence/web-mobile-dark.jpg).

A inspeção cobre as telas/estados listados, não uma auditoria completa de todos os
estados de acessibilidade, inglês ou tema do aplicativo inteiro. Nenhum token global
de tema foi modificado. Viewport temporário foi restaurado após os testes.

## Historical foundation

Antes do incremento web: 18 testes unitários, 169/169 linhas e 5 integrações
validaram apenas a fundação. Esses resultados foram substituídos pelo escopo maior
acima, sem alegar que o incremento atual conclui Android ou toda a especificação.

Verificação final: teste unitário adicional confirmou mensagens pt-BR/inglês conforme
idioma ativo. `git diff --check` global aponta whitespace em alterações preexistentes
de `core` (fora desta feature); o escopo dos arquivos desta entrega passou.

### Navigation order adjustment — 2026-11-30

- Pedido do usuário: posicionar Atividades personalizadas imediatamente após Visão geral.
- Sidebar ajustada, preservando autorização, destaque ativo e fechamento do menu móvel.
- Regressão verifica a ordem dos links; suíte frontend: 153 testes aprovados.
- Comando: `uv run npm --prefix frontend run test:coverage -- --coverage.include='app/components/workspace/WorkspaceSidebar.vue' --coverage.reportsDirectory=coverage/sidebar-order` (Node 24 no PATH conforme acima).
- Sidebar: 25/25 linhas, 100%; branches 95,65%. Whitespace verificado.
- Cópia de prévia local atualizada; sem nova inspeção visual neste ajuste de ordem.

### Isolated Jatobá preview — 2026-11-30

A pedido do usuário, prévia publicada na LAN em `http://192.168.10.1:18767/`.
Container `babybuddy-custom-preview`, imagem local `babybuddy-custom-preview:20261130`,
reinício `unless-stopped`, limite 1 CPU/768 MiB. Executa no Jatobá sem túnel ou
processo dependente do computador local. Bind exclusivo em `192.168.10.1`.

Fonte/cópia de build: `~/builds/babybuddy-custom-preview-20261130/source`;
volume independente: `~/builds/babybuddy-custom-preview-20261130/config`.
SQLite contém somente os dados sintéticos da prévia anterior. Nenhum volume do
Baby Buddy existente na porta 18766 foi alterado. Não é publicação de produção.

Build Docker remoto baseado em `deploy/release/Dockerfile`, com cópia temporária
`Dockerfile.preview` adicionando o app `custom_activities` e allowlist correspondente
no `.dockerignore` remoto. Mantém runtime distroless, Nginx interno, `/config` e
bootstrap existente. Compilação concluída; logs `build.log` e `build-final.log` no
diretório remoto. O snapshot inclui as alterações locais existentes no workspace.

Validação HTTP pela LAN: frontend 200, sessão 200, login com CSRF 200, catálogo
customizado 200 e histórico concluído 200. Container em execução. Não houve nova
inspeção visual nesta publicação. Migrações aplicadas somente na base sintética.

Para parar a exposição sem apagar dados:
`ssh jatoba docker stop babybuddy-custom-preview`.
Para retomar: `ssh jatoba docker start babybuddy-custom-preview`.

### Overview entry point — 2026-11-30

- Visão geral é o primeiro grupo do catálogo de navegação; Atividades personalizadas
  continua imediatamente após ela. Ocorrências passa a vir depois desses itens.
- Entrada sem fragmento já resolve `/overview`; preservar links diretos intencionais.
- 22 testes backend aprovados; catálogo 41/41 linhas e branches 100%.
  Comando: `uv run coverage run --rcfile=.coveragerc.custom-activities --source=dashboard.workspace.catalog -m django test api_v2.tests.test_workspace_unit --settings=babybuddy.settings.test`.
- 38 testes frontend aprovados (`workspace.test.ts`, `customActivities.test.ts`),
  incluindo abertura padrão e ordem dos links.
- Imagem remota `babybuddy-custom-preview:20261130-overview` publicada na mesma
  porta 18767, preservando o volume. API autenticada confirmou primeiro grupo
  `overview`; frontend, login, catálogo e histórico responderam 200.
- Container anterior preservado parado como `babybuddy-custom-preview-before-overview`,
  sem reinício automático, para eventual rollback; não executar ambos sobre o volume.

### Existing test data selected — 2026-11-30

A pedido do usuário, a porta 18767 passou a usar cópia atualizada da base já existente
no namespace `babybuddy-test`, substituindo somente o volume ativo da prévia.
Snapshot consistente obtido pela API SQLite online; base de origem não alterada.
Dados e mídia ficam no diretório remoto `maria-config`, irmão de `config`.
O volume sintético anterior permanece preservado e seu container foi parado/renomeado
para `babybuddy-custom-preview-synthetic`, com restart desativado.

Verificação: contagens preservadas nas 19 tabelas core existentes; os 3 arquivos de
mídia mantiveram SHA-256; SQLite integrity_check ok; frontend/sessão HTTP 200.
Conta `local` preservada, ativa e com capacidades de atividades personalizadas.
Conta sintética `preview` não existe nesta cópia. Senha não foi alterada.
Evidências e snapshot estão em `data/custom-activities-maria-20261130/`, ignorado
pelo Git. Sem sincronização automática entre as portas 18766 e 18767.
