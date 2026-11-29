# Desenvolvimento e validação

## Referências do repositório

- [Ambiente de desenvolvimento](../docs/contributing/development-environment.md).
- [Comandos Gulp](../docs/contributing/gulp-command-reference.md).
- [Orientações de contribuição](../docs/contributing/pull-requests.md).
- [Workflow de CI](../.github/workflows/ci.yml).

O CI declara Python 3.10 a 3.14 e Node 24. O `package.json` exige npm `^11.0.0`,
embora o guia de desenvolvimento ainda mencione npm 10.x. Conferir essa divergência
ao preparar o ambiente; não há ambiente local validado neste levantamento.

## Convenção obrigatória: uv

Usar `uv` para versões Python, ambiente virtual, dependências e execução dos
comandos do projeto. Executar Django, testes, linters e scripts com `uv run`.
Não usar `pip`, `pipenv`, `poetry` ou Python diretamente no fluxo do projeto.

Com o ambiente e as dependências preparados, os comandos devem seguir este formato:

```bash
uv run python manage.py check --settings=babybuddy.settings.development
uv run python manage.py test core --settings=babybuddy.settings.test
uv run black . --check --diff
```

Substituir `core` pelo módulo ou caso de teste relacionado à mudança. Para alterações
funcionais, selecionar testes de modelo, formulário, view, API ou relatório conforme
o comportamento afetado e cumprir as verificações de contribuição aplicáveis.

Após a migração, `pyproject.toml` e `uv.lock` devem definir as dependências, mantidas
por `uv add`, `uv remove`, `uv lock` e `uv sync`. Os exemplos acima não comprovam que
o ambiente já esteja preparado.

Node/npm continuam responsáveis pelas dependências JavaScript e pelos assets;
seus comandos do projeto também devem ser executados por `uv run`.

## Estado da migração

O repositório ainda possui `Pipfile`, e as tarefas Gulp invocam Pipenv internamente.
Não há `pyproject.toml` ou `uv.lock` neste levantamento. A adoção foi registrada como
convenção; a migração de dependências, scripts e CI ainda precisa ser implementada.

Executar `uv run gulp test` sem adaptar essas chamadas internas continuaria usando
Pipenv. A migração deve preservar as verificações de Python, templates, formatação,
estilos e cobertura, incluindo os testes isolados em `gulpfile.config.js`.

## Testes unitários e cobertura obrigatórios

Todo comportamento executável novo ou alterado deve ser acompanhado por testes
unitários. Usar mocks ou fakes nas fronteiras com banco, rede, serviços externos,
arquivos, relógio e aleatoriedade conforme necessário. A implementação testada
deve permanecer real, com verificações de resultados e regras de negócio.

Exigir **pelo menos 95% de cobertura de linhas do código de produção novo ou
alterado em cada feature**, medida apenas com os testes unitários. Incluir código
não executado no escopo; não usar a média do projeto, testes de integração ou
exclusões artificiais para alcançar a meta.

Cobrir sucesso, erros, permissões, validações e casos de borda pertinentes. Testes
de integração Django complementam os unitários para verificar comportamento real
de ORM, constraints, transações e rotas. Executar as verificações de regressão
aplicáveis e registrar resultados e cobertura em `tasks.md`, sempre usando `uv run`.

Há um limite local de 95% em [.coveragerc.unit](../.coveragerc.unit), inicialmente
para `api_v2` e o URLconf alterado, ampliado para a projeção do dashboard,
configuração sandbox e importação local. Executar apenas a suíte unitária nessa medição:

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit --settings=babybuddy.settings.test
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage report --rcfile=.coveragerc.unit
```

Esses comandos usam um ambiente preparado pelo uv com as dependências do checkout,
enquanto a migração para `pyproject.toml` permanece pendente. Ampliar o escopo medido
e a suíte unitária conforme novas features forem criadas. A integração desse
bloqueio ao CI ainda precisa ser configurada.

O [frontend Nuxt](../frontend/README.md) tem suíte Vitest independente com limite
de 95% de linhas em `frontend/vitest.config.ts`. Executar também typecheck, build
e inspeção visual. A cópia local não necessita de acesso ou credenciais da VM.

A configuração atual em [.coveragerc](../.coveragerc) tem exclusões e um conjunto
de módulos que precisam ser revistos antes de usá-la para a medição unitária.
Não há comprovação de 95% unitários para todo o código legado. Uma implementação não deve ser marcada como
concluída sem testes passando e evidência de cobertura no escopo definido.

Alterações exclusivamente documentais exigem revisão e validação dos documentos.
Testes e cobertura reduzem o risco de regressão, mas não garantem ausência de falhas.

## Cuidados do fluxo existente

- O fluxo legado relaciona `Pipfile` e `requirements.txt`; na migração, definir
  como os ambientes de implantação obterão as dependências a partir do fluxo uv.
- Mudanças em `static_src` exigem reconstrução e atualização dos estáticos
  versionados, conforme `gulp updatestatic` e o guia de contribuição.
- Mudanças nas traduções seguem o [guia específico](../docs/contributing/translation.md).
- Novos campos e mudanças de schema precisam das migrations correspondentes.
- Registrar na especificação comandos executados, resultados e limitações reais.

Para a criação desta pasta, a verificação apropriada é revisar conteúdo, referências
locais e diff. Isso não exige inicializar banco ou executar a suíte da aplicação.

## Atualização do fluxo de dependências — 2026-11-29

A fonte atual é `pyproject.toml` com resolução versionada em `uv.lock`.
`Pipfile` e `requirements.txt` da raiz foram removidos. Use `uv sync --frozen`
para preparar o ambiente, `uv run` para executar comandos e `uv add`/`uv remove`
para alterar dependências. O lock suporta Python 3.11–3.14; a imagem de produção
usa Python 3.13. O limite mínimo reflete as dependências já fixadas no projeto.

No build de produção, `uv sync --frozen --no-dev --no-install-project` prepara
`/opt/venv`. Somente o ambiente e as bibliotecas de execução seguem para o estágio
distroless. Gulp e o setup do CI também usam uv; envolver um comando Pipenv não
faz mais parte desse fluxo. O requirements de documentação é separado do runtime.
