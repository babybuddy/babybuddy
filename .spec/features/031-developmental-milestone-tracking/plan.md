# 031 — Technical Plan

Reference: [specification](spec.md).

## Proposed solution

`core/milestones/domain.py` contém regras puras: aniversários mensais com ajuste
para último dia válido, interpolação decimal, janela de calendário, sobreposição
e estado histórico. Não depende de Django, HTTP, banco ou relógio global.

`catalog.py` declara os 58 textos ingleses como literais gettext extraíveis,
metadados versionados e identificadores estáveis. Nenhuma rede é consultada em
runtime. As fontes e o recorte editorial vêm da feature 030.

`services.py` é a fronteira de aplicação/persistência: exige conta ativa e não
expirada, verifica permissões, busca a criança e suas observações e invoca o domínio.
A apresentação é construída com o idioma ativo. `update_or_create` e a constraint
única tornam a gravação atômica/idempotente; remover uma observação é idempotente.

`core.MilestoneAchievement` guarda criança, código e data, com cascade na remoção
da criança e constraint `(child, code)`. Migration 0051 cria somente essa tabela,
sem transformar SQLite/PostgreSQL nem alterar registros anteriores.

A API `/api/v2/milestones/` recebe `child_id` e `day`; retorna período, permissões
e itens ordenados. POST `/api/v2/milestones/observation/` recebe criança, código,
data e estado desejado. Schemas tipados recusam campos desconhecidos. Sessão é
herdada explicitamente do NinjaAPI; POST tem `csrf_protect`. Nenhuma rota DRF muda.

A página Nuxt usa `useResource`, `AsyncState`, `ChildSelector`, `Button` e
`ActivityIcon`. Redefinir contexto invalida respostas antigas; mutação captura
contexto e não atualiza nem apresenta erros em outra criança após navegação.
Cores usam tokens semânticos existentes, sem mudar tokens compartilhados.

## Permissions

- Leitura: `core.view_child` e `core.view_milestoneachievement`.
- Marcar/atualizar: leitura mais `core.add_milestoneachievement` e `core.change_milestoneachievement`.
- Desfazer: leitura mais `core.delete_milestoneachievement`.
- Não introduzir uma política por criança inexistente: o projeto atual usa permissões
  globais de modelo. As consultas e escritas são sempre filtradas pela criança.
- O mecanismo existente do grupo somente leitura concede view aos modelos core.
  Não ampliar automaticamente permissões de outros grupos.

## Impacts

Nova tabela e endpoints; capability opcional `can_milestones` no workspace. Menu
usa essa capability; acesso direto continua protegido no backend. API legada,
configuração de deploy, dados existentes e fluxos de cuidado preservados.
Traduções pt-BR são adicionadas ao catálogo existente; outros idiomas usam fallback
em inglês para mensagens ainda não traduzidas.

## Validation strategy

Unidades Python: relógio, ORM e autenticação substituídos por mocks nas fronteiras.
Domínio exercitado sem mocks nas regras. Coverage da feature inclui catálogo,
modelo, migration, mensagens, serviço e endpoint, inclusive código não executado.
Linhas novas nos módulos compartilhados também foram conferidas via JSON de coverage.

Unidades Vue: rede falsa, mudanças de contexto e data, erro, retry, marcação,
desfazer, leitura, futuro, seletor e navegação. Medição própria do componente e
verificação adicional dos componentes compartilhados.

Integração em SQLite descartável: constraints, registros, permissões, sessão,
CSRF, payloads, leitura histórica e isolamento. Navegador usa banco temporário
independente, com duas crianças fictícias. Verificar claro/escuro e largura móvel.

## Limitations

Catálogo inicial e textos editoriais, sem ampliação das faixas da feature 030.
Idade cronológica; datas da referência decimal são aproximadas. Observações são
estado atual com data de conquista, não um log de auditoria de edições. Marcos
antigos já atingidos e fora da janela deixam de aparecer nessa consulta.
