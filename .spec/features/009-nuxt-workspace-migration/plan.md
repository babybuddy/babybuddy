# 009 — Technical Plan

Referências: [spec](spec.md), [tarefas](tasks.md).

Criar catálogo explícito de recursos e serviços de aplicação no app dashboard.
Reutilizar ModelForms Django existentes para validação, invariantes, etiquetas,
consumo transacional de timers e permissões. Camada de apresentação projeta campos,
valores, opções, erros e detalhes; routers Ninja tipados apenas validam transporte,
sessão/CSRF, chamam serviços e montam respostas. Sem schema ou migrations novas.

Frontend: componentes compartilhados para lateral/grupos, formulário/campo,
lista/detalhe, confirmação, paginação, timers e conta. Rotas internas
preservam navegação de voltar/avançar. Transporte de sessão e API em composables,
formatação independente e traduzida. Tokens semânticos para todos os temas.

Relatórios ficam fora desta entrega e mantêm suas rotas atuais. Conta/admin
seguem políticas existentes, sem ampliação de privilégios. Chaves não entram em
logs, listas ou respostas não solicitadas.

Testar unidades com ORM/rede/relógio substituídos nas fronteiras, mais integração
com banco temporário para CRUD, transações, CSRF e regras reais. Cobertura separada
>=95%, incluindo código não executado. Builds e testes Node no Docker do Jatobá;
backup antes do rollout, comparação de dados e revisão visual em todos os fluxos.

## Projection and reusable controls

A projeção dos ModelForms respeita `fieldsets`, `layout=choices` e
`layout=advanced`, sem inferir a apresentação apenas do tipo do model.
`ChoiceButtons`, `ToggleChoice`, `DateTimeField` e `TagPicker` concentram os
controles usados por `DataForm`/`FormField`. A API fornece limites e traduções;
a UI preserva controles nativos acessíveis, agrupamento, ordem e valores.

`useTimer` separa relógio/sincronização da apresentação; `useQuickTimer` é
compartilhado pelo menu de adição e página de timers. `ActivityIcon` concentra o
mapeamento semântico. A revisão visual compara telas clássicas e novas, com
registro separado dos testes unitários e de integração.
