# ChatGPT MCP Authorization — Plan

Django OAuth Toolkit implementa os contratos de protocolo, formulários de consentimento, persistência de concessões e tokens, PKCE S256, descoberta e registro dinâmico. Montar apenas as rotas necessárias. Usar as migrações do provedor com o banco configurado. O roteador MCP continua no Ninja e não ganha ferramentas de escrita.

A política do Baby Buddy restringe os destinos de retorno ao ChatGPT, verifica escopo, recurso e estado atual da conta e preserva a separação entre sessão de aplicativo e administração. Retornar aos clientes anônimos somente metadados públicos e o desafio de autenticação. A autorização depende de sessão do proprietário e consentimento com proteção CSRF.
