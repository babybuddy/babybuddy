# 031 — Tasks

References: [specification](spec.md), [technical plan](plan.md).

## Planning and implementation

- [x] Ler convenções, template, feature 030, permissões e componentes existentes.
- [x] Registrar semântica da janela e data de conquista.
- [x] Catálogo gettext com 58 registros e traduções pt-BR.
- [x] Domínio puro, persistência com unicidade, serviço e API Ninja.
- [x] Página integrada ao seletor de criança, menu e ícone compartilhado.
- [x] Histórico, vencidos, gravação, desfazer, vazio, erro e acesso somente leitura.
- [x] Esclarecer campo após dúvida do usuário: “Dia do acompanhamento” e texto de ajuda.
- [x] Testes, build, typecheck, validação visual e documentação.

## Validation evidence

Evidência da entrega inicial, antes da extensão 032. Para reproduzir a validação
do código atual combinado, usar os comandos e resultados de
[Custom Developmental Milestones](../032-custom-developmental-milestones/tasks.md).

### Unit coverage

- Python: **100% de linhas (122/122)** nos novos módulos de produção.
- Escopo: `core.milestones`, `core.milestone_models`, migration 0051 e `api_v2.milestones`.
- 29 testes: sete da feature e 22 de regressão workspace; nenhum usa banco real.
- Comandos:

```sh
uv run coverage run --rcfile=.coveragerc.milestones manage.py test api_v2.tests.test_milestones_unit api_v2.tests.test_workspace_unit --settings=babybuddy.settings.test --noinput
uv run coverage report --rcfile=.coveragerc.milestones
```

- Inspeção adicional: a mesma suite com `--source` incluindo `api_v2.workspace`,
  `api_v2.api`, `dashboard.workspace.i18n` e `core.models`; JSON confirmou execução
  das novas importações, capability e composição de mensagens. O arquivo
  `.coveragerc.unit` também passou a incluir o escopo novo, sem afirmar cobertura
  global do repositório.
- Frontend: **100% de linhas (31/31), branches (40/40)** no componente novo;
  arquivo de tipos incluído, sem linhas executáveis. 44 testes em três suites.

```sh
uv run npm --prefix frontend run test -- tests/milestones.test.ts tests/workspace.test.ts tests/workspaceParity.test.ts --coverage --coverage.include=app/components/workspace/MilestoneWorkspace.vue --coverage.include=app/lib/milestones.ts
```

- Medição adicional de `WorkspaceShell.vue`, `WorkspaceSidebar.vue`, `ActivityIcon.vue`
  e componente novo: **95,9% de linhas (117/122)** no conjunto. Linhas não cobertas
  são caminhos anteriores da sidebar/shell; registros JSON e testes específicos
  confirmam o novo roteamento, capability e ícone. O comando adicional usou
  `--coverage.thresholds.lines=0` para produzir o diagnóstico de arquivos
  compartilhados, não para substituir o gate de 95% do escopo entregue.

### Integration and build

```sh
uv run manage.py test api_v2.tests.test_milestones_integration --settings=babybuddy.settings.test --noinput
uv run manage.py makemigrations --check --dry-run --settings=babybuddy.settings.test
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm --prefix frontend run typecheck
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm --prefix frontend run build
```

- Dois testes de integração passaram: unicidade, idempotência, isolamento, histórico,
  datas inválidas, sessão, permissões, CSRF e capability de navegação.
- Migration check: nenhuma alteração pendente.
- Typecheck e build: passaram. Build com Node 24; avisos existentes sobre
  `css.devSourcemap` e métricas npm, sem erro de compilação.
- `msgfmt --check`: traduções compiladas; avisos de cabeçalho preexistentes
  (revisor, equipe e data de revisão), sem erro de mensagens.

### Browser verification

Prévia em `127.0.0.1:3021`, backend `127.0.0.1:8021`, SQLite temporário
`/tmp/babybuddy-milestone-preview.sqlite3`, duas crianças fictícias.

- Desktop, tema escuro: menu e ícone, seleção de criança, carregamento, datas
  localizadas, cards vencidos em vermelho e ordenação no topo.
- Desktop, tema claro: contraste dos rótulos, bordas e botões.
- Mobile 390×844, claro e escuro: cards empilhados, botões, campo de data e seletor;
  largura do documento 375, sem transbordamento horizontal em viewport 390.
- Estado sem criança: instrução visível.
- Gravação: “Abre as mãos espontaneamente” registrado; botão “Desfazer conquista”
  confirmado após resposta real da API e após trocar a data e voltar a hoje.
- Mudança para segunda criança: o mesmo marco continuou disponível para marcar,
  sem herdar a conquista da primeira.
- Estados de erro, readonly, futuro e antes do nascimento cobertos nos testes
  de componentes; não apresentados como inspeção visual completa desses estados.
- Não houve comparação com tela clássica: esta é funcionalidade nova, sem fluxo
  clássico correspondente migrado. Nenhum token compartilhado foi alterado.
- A última troca de rótulo e ajuda foi validada por teste de componente; a inspeção
  visual acima antecedeu esse ajuste textual.

## Completion

- [x] Resultado e limitações registrados.
- [x] Cobertura unitária acima de 95%, separada da integração.
- [x] Índice e guia atualizados.
- [x] Nenhum deploy, push ou migration em banco familiar.
