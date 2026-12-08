# 044 — Audit Trail

- Status: completed locally
- Created: 2026-12-01
- Updated: 2026-12-01
- Code reference: `feature/release-3.0.0`, `edcc091ede4f989e31bb47a723848c0c66adcf53`, com alterações locais preexistentes preservadas.

Related documents: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and objective

O histórico de atividades mostra cuidados, mas não identifica todas as alterações,
autores e valores anteriores. Disponibilizar trilha persistente consultável por
administradores. O usuário confirmou alterações de dados, login, logout e apps
conectados como escopo inicial.

## Scope and requirements

- RF-01: registrar criação, edição e exclusão dos modelos explicitamente listados
  em `audit/registry.py`, incluindo cuidados, configurações, usuários e permissões.
- RF-02: registrar login, logout, falha de login e criação, renomeação, substituição
  de credencial e revogação de aplicativos conectados.
- RF-03: identificar autor, data, origem e conexão quando conhecida; preservar
  identidades históricas após exclusão. Processos sem usuário ficam como sistema.
- RF-04: valores antes/depois apenas dos campos permitidos; nunca copiar senha,
  hash, token, cookie ou corpo de autenticação. Valores opacos de AppData e
  configurações registram apenas que mudaram. Último acesso não produz ruído.
- RF-05: consulta somente por administrador ativo, sessão web, com filtros por
  usuário, criança, ação, recurso, identificador e intervalo de datas, e paginação.
  Não oferecer edição, exclusão ou expurgo pela aplicação.
- RF-06: manter contratos legados e bancos SQLite/PostgreSQL. Não inventar histórico
  anterior à instalação; não modificar o banco existente durante desenvolvimento.
- RF-07: incluir atualizações condicionais dos serviços de countdowns e atividades
  personalizadas e conversão explícita de medidas, preservando controle de versão.
- RF-08: tela Nuxt traduzida, componentes e temas existentes, valores formatados
  no idioma/fuso ativo, estados vazio, carregamento, erro e paginação.

## Current behavior and sources

Inspeção: `dashboard/workspace/resources.py`, `api/serializers.py`,
`core/models.py`, `countdowns/services.py`, `custom_activities/services.py`,
`babybuddy/connected_apps.py`, `babybuddy/connected_sessions.py`, importadores
locais e `.spec/regras.md`. Sinais cobrem gravações individuais; `QuerySet.update`
não os emite. Referência: https://docs.djangoproject.com/en/5.2/ref/signals/ .
Não existe tela clássica de auditoria para migrar.

## Acceptance criteria

- [x] Eventos corretos em criação/edição/exclusão, relações, login/logout e apps.
- [x] Rollback remove dados e eventos juntos nos fluxos transacionais.
- [x] Atualizações condicionais sem sucesso não produzem evento.
- [x] Autor de API por token e sessão pareada identificado sem segredo persistido.
- [x] Usuários comuns, anônimos e apps não consultam a auditoria.
- [x] Identidades históricas sobrevivem à exclusão de usuários/crianças.
- [x] Testes unitários >=95% das linhas novas/alteradas, separados da integração.
- [x] Tela inspecionada em desktop/mobile claro/escuro; comandos registrados.

## Decisions and limits

Retenção sem expurgo automático nesta entrega. Consulta não restaura versões.
Escritas SQL externas e bulk APIs arbitrárias não fazem parte da captura; novos
serviços precisam integrar `audited_update` ou gravações individuais. Fixtures
`raw=True`, tabelas derivadas de percentis, infraestrutura de sessão/notificação e
conteúdo binário de anexos não são copiados. Ajustes de timestamps de importação
não são eventos de negócio. A trilha não é proteção contra um administrador com
acesso direto ao banco. Persistência é atômica com alterações nos serviços e
requisições mutantes; chamadas ORM isoladas fora de transação devem ser envolvidas
em `transaction.atomic` pelo chamador para ter essa garantia.

## Outcome

Implementado e validado localmente. API e tela administrativas com trilha de
alterações e acesso; eventos preservam identidades históricas e não copiam
credenciais. Testes, cobertura, migração e inspeções em [tasks.md](tasks.md).
Não publicado nem implantado; nenhum banco da família foi alterado.
