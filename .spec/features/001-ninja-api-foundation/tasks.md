# 001 — Tarefas

Referências: [especificação](spec.md) e [plano](plan.md).

- [x] Registrar convenção Ninja e prefixo separado.
- [x] Criar composição, schema e endpoint de liveness.
- [x] Criar testes unitários e de roteamento separados.
- [x] Atualizar dependências e documentação.
- [x] Verificar cobertura unitária mínima de 95%.
- [x] Executar regressões e revisar o diff.

## Evidências

Todos os comandos foram executados com uv e dependências de `requirements.txt`,
sem usar Pipenv. A preparação usa `--no-project --with-requirements requirements.txt`
enquanto o checkout ainda não tem `pyproject.toml`.

| Verificação | Resultado |
| --- | --- |
| Novos testes (`api_v2.tests`) | 13 testes passaram: 7 unitários e 6 de roteamento |
| Cobertura exclusivamente unitária | 100%, 22 instruções e nenhuma ausente |
| Black nos arquivos Python novos e URLconf | 7 arquivos conformes |
| Teste legado isolado de recuperação de senha | 1 teste passou |
| Suíte de regressão existente | 571 testes passaram |
| Referências locais e espaços em branco | 13 documentos validados; `git diff --check` passou |

## Comandos

```bash
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests --settings=babybuddy.settings.test
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit --settings=babybuddy.settings.test
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage report --rcfile=.coveragerc.unit
uv run --no-project --with black black --check api_v2 babybuddy/urls.py
uv run --no-project --with-requirements requirements.txt python manage.py test api babybuddy core dashboard reports webhooks --exclude-tag=isolate --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py test babybuddy.tests.tests_views.ViewsTestCase.test_password_reset --settings=babybuddy.settings.test
```

## Escopo da cobertura

`api_v2/api.py`, `api_v2/health.py`, `api_v2/__init__.py` e `babybuddy/urls.py`:
100% em cada arquivo. O pacote de testes fica fora do denominador. A suíte unitária
usa request mockado e o cliente leve do Ninja, sem banco ou serviços externos.
Os testes de roteamento com o cliente Django não entram nessa medição.

## Limitações

Nenhum deploy foi realizado. Não foi medido 95% unitários de todo o sistema legado.
A migração integral para uv e o bloqueio de cobertura no CI continuam pendentes.
