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

## OpenAPI routing verification — 2026-12-18

A lista de rotas esperadas agora inclui POST /api/v2/mcp/. O teste confere
autenticação HTTP Bearer, corpo JSON obrigatório e uma única rota documentada,
preservando o alias sem barra. Sem alteração no serviço em execução.

Jatobá, Podman localhost/bb-lint:382, mcproute.PoJDVx. Após uv sync --frozen
--no-install-project, foram repetidos os comandos acima com api_v2.tests.test_routing
na integração. Passaram 7 testes unitários (177/177 linhas) e 22 de integração
e regressão. Na API pública, o acesso anônimo retornou 401 com descoberta
OAuth. initialize, tools/list e tools/call com workspace_workspace responderam
200 usando Bearer. Catálogo com 30 ferramentas de leitura. Consentimento na
conta ChatGPT do usuário não verificado.
