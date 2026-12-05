# 034 — Technical Plan

SessionOutput ganha lista de idiomas (compatível). Novo POST público Ninja
session/language com CSRF valida settings.LANGUAGES, retorna sessão traduzida e
cookie LANGUAGE_COOKIE_NAME com atributos configurados. Usuários autenticados
continuam usando configuração do perfil. Componente reutilizável antes da tela
login/reset, useCare serializa mudanças e preserva formulário. Testes unitários,
HTTP integrado, build e inspeção visual claro/escuro/mobile.
