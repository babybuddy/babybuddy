# 043 — Technical Plan

Router Ninja `/api/v2/session/connect/`, payload key e bootstrap CSRF existente.
Serviço `connected_sessions.establish` usa autenticação de ConnectedApp, login
Django e vínculo ID/hash na sessão. Middleware após autenticação verifica usuário,
hash atual e revogação em cada chamada. Sessões derivadas ficam limitadas à API v2
e mídia; gerência de conexões, credencial legada, contas, usuários e recuperação
de senha não é acessível por elas. Usuário/senha e sessões web não mudam.

Rotas de cuidado mantêm suas próprias permissões e CSRF. Sem migração de dados.
Testar unidade isolando ORM/login/sessão, e integração SQLite/PostgreSQL com duas
conexões, múltiplas sessões, rotação/revogação e conta inativa/expirada. Fonte móvel
em ../babybuddy-for-android/.spec/features/034-qr-app-pairing/.
