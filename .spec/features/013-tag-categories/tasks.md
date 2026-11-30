# Tag Categories — Tasks

- [x] Especificar categorias cadastráveis, escopo e preservação de registros.
- [x] Modelos, migration, validação e integração Ninja.
- [x] Componentes, tradução e testes.
- [x] Cobertura e regressões; registrar limitações visuais e implantação.

## Validação — 2026-11-30

- Cadastro/edição de categorias via CRUD Ninja existente; categoria opcional em
  etiquetas; migration 0041 apenas cria categoria e adiciona FK com SET_NULL.
- Seleção múltipla reutilizável, agrupamento e filtragem por formulário;
  etiquetas já vinculadas não são removidas por mudanças no escopo.
- Catálogo pt_BR atualizado e compilado. Categorias são dados cadastrados pelo usuário.

Unidades backend (31 testes):
`uv run coverage run --rcfile=.coveragerc.tag-categories -m django test api_v2.tests.test_tag_categories_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit --settings=babybuddy.settings.test --noinput`
seguido de `uv run coverage report --rcfile=.coveragerc.tag-categories`:
core/tag_categories.py 20/20, core/tag_category_forms.py 14/14 e
form_projection.py 92/92: 100% em cada módulo, total 126/126.

Integração separada: `uv run manage.py test api_v2.tests.test_tag_categories_integration api_v2.tests.test_workspace_integration --settings=babybuddy.settings.test --noinput`:
13 testes passaram, incluindo migration, escopos, nome duplicado, permissões,
exclusão da categoria preservando etiquetas/vínculos e seleção existente fora do escopo.

Frontend: `uv run npm --prefix frontend run test:coverage`: 86 testes/11 arquivos
passaram. Linhas nos componentes alterados: TagPicker 100%, MultiChoice 100%,
FormField 100%, RecordList 100%, ActivityIcon 100%, WorkspaceSidebar 95,45%.
Suíte focal também passou (21 testes), TagPicker/MultiChoice 40/40 linhas (100%).
`uv run npm --prefix frontend run typecheck` passou; Nuxt avisa que o Node 20 local
está fora da faixa suportada. A imagem de build usa Node 24.

Verificação visual em prévia local com componentes reais e dados fictícios:
desktop 1280px e celular 390px, tema claro; celular 390px no tema escuro.
Seleção múltipla de formulários e inclusão de etiqueta verificadas no navegador,
sem transbordamento observado. Não equivale a validar todos os fluxos autenticados
na instalação pública. A tela clássica exigia login na comparação anterior.

Não houve migration nem implantação em produção. Atualização exige nova imagem e
execução da migration 0041. Não foram incluídas as alterações Meta preexistentes
sugeridas por makemigrations para outros modelos.
