# 001 — Plano técnico

## Composição e dependências

`api_v2/api.py` compõe o `NinjaAPI` com namespace próprio e autenticação Django
por sessão. `api_v2/health.py` contém o router e o schema tipado de liveness.
O URLconf principal monta essa composição em `/api/v2/` antes da API DRF.

Não há modelo, persistência, migration ou regra de negócio nesta entrega. A camada
HTTP retorna uma resposta estática. A organização permite acrescentar routers
que chamem casos de uso independentes de HTTP nas próximas features.

Adicionar Django Ninja 1.8.0 ao `Pipfile` e `requirements.txt` para manter compatibilidade
com a instalação existente. Executar comandos com `uv run --with-requirements
requirements.txt`, sem invocar Pipenv. Não substituir os gerenciadores e o CI
legados nesta feature.

## Validação

- Testes unitários do handler com request mockado, contrato de resposta, rejeição
  de escritas, configuração de autenticação e montagem independente das APIs.
- Testes de integração de roteamento com cliente Django: URLconf e middleware reais,
  docs, schema, health, 404 para rota v2 inexistente e resolução das rotas DRF.
- Suíte existente para detectar regressões da montagem no URLconf compartilhado.
- `.coveragerc.unit` mede somente a suíte unitária, cobrindo `api_v2` e o URLconf
  alterado, com limite mínimo de 95%. Os testes são excluídos do denominador;
  código de produção não executado permanece incluído. A configuração deve ser
  ampliada conforme futuras features acrescentarem módulos.
- Incluir `api_v2` na configuração geral de cobertura existente.

## Referências

- [Versionamento no Django Ninja](https://django-ninja.dev/guide/versioning/).
- [Testes no Django Ninja](https://django-ninja.dev/guide/testing/).
- [Autenticação no Django Ninja](https://django-ninja.dev/guide/authentication/).

## Limites

O DRF continua sendo responsável pela API atual. Autenticação por sessão no Ninja
não substitui as regras de permissão por modelo do DRF. Health não verifica
disponibilidade de dependências. O bloqueio unitário é executado localmente;
a integração da nova medição ao CI permanece pendente.
