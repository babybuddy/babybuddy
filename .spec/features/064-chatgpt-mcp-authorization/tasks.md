# ChatGPT MCP Authorization — Tasks

- [x] Integrar descoberta RFC 9728/8414, registro RFC 7591, PKCE, consentimento, tokens rotativos e revogação.
- [x] Preservar a autenticação anterior e reconhecer a URL com ou sem barra final.
- [x] Validar o fluxo através de rotas HTTP e banco temporário Django. Incluir tentativa com verificador incorreto, reuso de código e consulta após revogação.
- [x] Registrar instruções para o usuário em docs/mcp.md.

Com DJANGO_SETTINGS_MODULE=babybuddy.settings.test:

```sh
uv run coverage run --source=babybuddy.mcp_oauth,babybuddy.mcp_oauth_urls,api_v2.mcp manage.py test api_v2.tests.test_mcp_oauth_unit api_v2.tests.test_mcp_unit
uv run coverage report -m
uv run manage.py test api_v2.tests.test_mcp_oauth_integration api_v2.tests.test_mcp_integration api_v2.tests.test_connected_apps_integration babybuddy.tests.tests_access_expiry
```

Sete testes unitários com dependências isoladas, 175 de 175 linhas cobertas. Quinze testes de integração e regressão passaram separadamente. O ensaio usa cliente HTTP de teste e conta de teste. A instalação e o consentimento na conta ChatGPT do usuário são verificações distintas.
