# Token Authenticated MCP Server — Tasks

- [x] Revisar autenticação pessoal, aplicativos conectados e contratos Ninja.
- [x] Implementar descoberta, consulta, paginação conforme a API de origem e leitura binária por partes.
- [x] Documentar configuração e limites em docs/mcp.md.
- [x] Validar separadamente unidades do adaptador e integração com autenticação e banco de teste.

Com DJANGO_SETTINGS_MODULE=babybuddy.settings.test, executar:

```sh
uv run --no-sync coverage run --source=api_v2.mcp --data-file=/tmp/bb-mcp-cov manage.py test api_v2.tests.test_mcp_unit
uv run --no-sync coverage report --data-file=/tmp/bb-mcp-cov
uv run --no-sync manage.py test api_v2.tests.test_mcp_integration api_v2.tests.test_connected_apps_integration babybuddy.tests.tests_access_expiry
```

4 testes unitários passaram. Cobertura de linhas de api_v2/mcp.py: 100%. Dependências de credenciais, resolução de URLs e streams isoladas nos testes unitários. 14 testes de integração e regressão passaram, incluindo leitura autorizada, acesso negado e revogação com sessão web ainda presente. Sem deploy ou ensaio com um cliente MCP externo.
