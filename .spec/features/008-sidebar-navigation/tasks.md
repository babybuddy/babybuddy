# 008 — Tasks

Referências: [especificação](spec.md) e [plano técnico](plan.md).

## Especificação

- [x] Registrar a ordem solicitada e Medicações como menu próprio.
- [x] Conferir navegação atual e referências clássicas.
- [x] Registrar reutilização, permissões, temas e critérios de aceite.
- [x] Atualizar índice e validar referências locais dos documentos.

## Implementação integrada à 009

- [x] Mapear destinos/submenus e documentar estado da migração para Nuxt.
- [x] Implementar definição compartilhada e componentes reutilizáveis.
- [x] Aplicar ordem, permissões e estados no desktop e no celular.
- [x] Criar testes e atingir cobertura unitária de linhas >=95% no escopo alterado.
- [ ] Validar contratos afetados e revisar visualmente todos os temas e estados.
- [ ] Registrar comandos, resultados e evidências antes de concluir a feature.

## Evidências da etapa inicial (documental)

Somente documentação, em 29/11/2026. Ordem revisada contra o pedido do usuário;
links locais e estrutura spec/plan/tasks validados. Nenhuma alteração de código,
banco ou ambiente de execução. Testes de aplicação e cobertura não se aplicam
a esta etapa documental; são obrigatórios para a futura implementação.

## Atualização da implementação

Navegação compartilhada em WorkspaceSidebar/WorkspaceShell, com sete grupos na ordem
aprovada, filtragem de permissões e área auxiliar de conta/administração.
Etiquetas ficam fora de Atividades. Destinos de cuidados, timers, histórico,
crianças e conta usam rotas Nuxt. Relatórios permanecem adiados. Evidências de
testes e revisão visual estão na [009](../009-nuxt-workspace-migration/tasks.md).

### Calendar navigation — 29/11/2026

Calendário movido para imediatamente após Visão geral. Ordem validada por teste
unitário e navegador; evidências da entrega em ../004-medication-calendar/tasks.md.
