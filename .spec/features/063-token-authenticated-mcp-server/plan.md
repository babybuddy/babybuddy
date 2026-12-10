# Token Authenticated MCP Server — Plan

Montar o transporte HTTP sem estado no roteador Ninja v2. Autenticar o cabeçalho Bearer usando o autenticador existente. Publicar esquemas a partir do OpenAPI das operações GET selecionadas, encaminhando argumentos e a identidade autenticada às consultas Django existentes. A camada MCP adapta o protocolo e não calcula indicadores nem redefine permissões. Downloads autorizados usam blocos limitados. Preservar rotas, banco e contêiner existentes.

Referência de transporte: https://modelcontextprotocol.io/specification/2025-06-18/basic/transports
