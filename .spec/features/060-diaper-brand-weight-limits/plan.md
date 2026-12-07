# 060 — Technical Plan

Reference: [specification](spec.md).

Persistir marca e limites no próprio Child; JSON validado com chaves fixas evita
criar catálogo global ou acoplar configuração ao estoque/tamanho atual. Migração
aditiva com valores vazios mantém SQLite/PostgreSQL e o comportamento existente.

Política pura valida a tabela sem HTTP/ORM. Adaptador de validação Django integra
modelo e formulário. Mixin do ChildForm projeta campos numéricos tipados e trata
modo padrão/personalizado; o mesmo caso de uso serve clássico, Ninja e Android.
Limites são calculados no backend; clientes só apresentam a previsão recebida.

Nuxt e Android agrupam os campos no perfil, reutilizando seus controles atuais,
tradução e cores sem modificar tokens globais ou criar uma tela de demonstração.
Unitários isolam persistência, relógio e rede; integração verifica gravação,
autorização, preservação por omissão, migração e isolamento entre crianças.
Builds/testes em Docker Jatobá, Python/Node por uv run.
