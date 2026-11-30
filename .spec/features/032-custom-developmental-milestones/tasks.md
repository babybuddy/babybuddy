# 032 — Tasks

References: [specification](spec.md), [technical plan](plan.md).

## Implementation

- [x] Partir do template e integrar à feature 031.
- [x] Modelo com UUID, faixa decimal, validação Django e constraint de banco.
- [x] Formulário projetado, catálogo combinado e metadados opcionais.
- [x] Schemas Ninja, sessão, CSRF, permissões e capability de criação.
- [x] Tela com DataForm/ToggleChoice e seletor de criança compartilhado.
- [x] Visto antes no cadastro e na lista; validação de data e criação atômica.
- [x] Traduções pt-BR e fontes preservadas.
- [x] Testes, cobertura, integração, typecheck, build, navegador e documentação.

## Validation evidence

### Unit coverage

Python: **100% de linhas (226/226)** em `core.milestones`, `core.milestone_models`,
migrations 0051/0052 e `api_v2.milestones`. 34 testes unitários incluindo regressão
workspace; mocks nas fronteiras ORM, relógio, constraints e transação.

```sh
uv run coverage run --rcfile=.coveragerc.milestones manage.py test api_v2.tests.test_milestones_unit api_v2.tests.test_custom_milestones_unit api_v2.tests.test_workspace_unit --settings=babybuddy.settings.test --noinput
uv run coverage report --rcfile=.coveragerc.milestones
```

Frontend: **100% de linhas (53/53), branches (74/74) e funções (33/33)** nos
componentes de página/editor; 48 testes em quatro suites. Arquivo de tipos
incluído, sem linhas executáveis. Rede substituída por fake. Suites também
cobrem rota no shell, navegação e botão condicionado à permissão.

```sh
uv run npm --prefix frontend run test -- tests/milestones.test.ts tests/customMilestones.test.ts tests/workspace.test.ts tests/workspaceParity.test.ts --coverage --coverage.include=app/components/workspace/MilestoneWorkspace.vue --coverage.include=app/components/workspace/MilestoneEditor.vue --coverage.include=app/lib/milestones.ts
```

### Integration and build

```sh
uv run manage.py test api_v2.tests.test_milestones_integration api_v2.tests.test_custom_milestones_integration --settings=babybuddy.settings.test --noinput
uv run manage.py makemigrations --check --dry-run --settings=babybuddy.settings.test
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm --prefix frontend run typecheck
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm --prefix frontend run build
```

Resultado final: typecheck e build com Node 24 passaram; nenhuma migration
pendente. `git -c core.whitespace=cr-at-eol diff --check` e links dos documentos
passaram. Nenhum teste falhou. Avisos de build limitados a configurações npm
e `css.devSourcemap` já existentes.

Cinco testes de integração: definição na projeção, constraint, observação por
criança, rollback após falha simulada da segunda escrita, validação de data,
permissões, sessão e CSRF. Coverage de integração não entra no gate unitário.

### Browser verification

Prévia isolada `127.0.0.1:3021`/`:8021`, banco temporário da feature 031,
criança fictícia Second Baby, nascimento 01/10/2026.

- Desktop claro: Novo marco, campos localizados, intervalo, fonte opcional e
  seletor de criança. O controle Visto antes foi ajustado para reutilizar ToggleChoice.
- Mobile 390×844 escuro: campos empilhados, controle selecionado reconhecível,
  data anterior e ações de salvar/cancelar fixas sem sobreposição ao último campo.
- Criação real de Preview milestone (1–3 meses), Visto antes em 20/10/2026:
  retorno à lista com estado Atingido, fonte Marco personalizado e data correta.
- Marco existente “Eleva a cabeça de bruços”: Visto antes em 25/10/2026 salvo;
  estado passou a Atingido e a data do acompanhamento permaneceu 30/11/2026.
- Retorno ao tema claro e viewport padrão ao terminar.
- Falhas de API, readonly, validações e cancelamento também exercitados em testes
  unitários/integrados; não afirmar inspeção visual de todos esses estados.
- Tela nova; nenhum fluxo clássico foi migrado ou substituído.

## Completion

- [x] Especificação, índice e guia atualizados.
- [x] Nenhum deploy, push ou migration em banco familiar.
- [x] Validar resultado final das suites e build antes de entregar.
