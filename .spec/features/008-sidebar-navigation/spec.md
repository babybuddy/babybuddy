# 008 — Sidebar Navigation

- Estado: em implementação, integrada à feature 009.
- Criada em: 2026-11-29.
- Referência: master, 1638cfb02e2681c5a0c2f24fdf8d20048fda995a, com alterações locais.

Referências: [plano técnico](plan.md) e [tarefas](tasks.md).

## Problema e objetivo

A lateral do Nuxt contém apenas Visão geral, Histórico de atividades, Medicações
e Crianças. Medidas, Atividades e Timers ficaram na interface clássica.
Organizar os menus de cuidados entre a visão geral e os acessos finais de
histórico e crianças, como parte da evolução para o novo frontend.

## Ordem definida

| Posição | Nome no código | Rótulo em português |
| --- | --- | --- |
| 1 | Overview | Visão geral |
| 2 | Calendar | Calendário |
| 3 | Measurements | Medidas |
| 4 | Activities | Atividades |
| 5 | Timers | Timers |
| 6 | Medications | Medicações |
| 7 | Activity history | Histórico de atividades |
| 8 | Children | Crianças |

Visão geral abre a lista, seguida de Calendário. Medidas, Atividades, Timers e Medicações formam o bloco
de cuidados. Histórico de atividades e Crianças encerram a lista, nessa ordem.
“Por último” significa a ordem dos itens, sem exigir fixação no rodapé da tela.
Medicações é um menu próprio, não apenas um item dentro de Atividades.

## Escopo e requisitos

- A etapa inicial foi somente documental; a implementação foi autorizada posteriormente na feature 009.
- A implementação deve incluir os menus e submenus pertinentes, usando
  componentes reutilizáveis e uma definição compartilhada de navegação.
- Manter a mesma ordem relativa no desktop e no menu móvel.
- Respeitar permissões existentes de consulta e criação. Não apresentar ações
  sem autorização ou grupos expansíveis vazios após filtrar permissões.
- Identificar o item ativo e permitir expansão por teclado com estado acessível.
  Troca de fralda reutiliza o ícone próprio já existente.
- Usar traduções Django e estilos compartilhados, com suporte completo aos temas
  conforme o AGENTS.md.
- Todos os rótulos de menus/submenus, ações, tooltips e textos acessíveis devem
  vir do sistema de tradução. Origem em inglês e catálogos Django, sem português
  fixo nos componentes; respeitar o idioma ativo em desktop e celular.
- A direção é trazer os fluxos para Nuxt. Um item na lateral não significa que
  seu formulário já foi migrado: documentar o estado real de cada destino.
- Esta spec não amplia tratamentos, calendário ou countdowns das features
  002/003/004. Conferir destinos e submenus antes da implementação, sem acrescentar
  funcionalidades nesta etapa.

## Levantamento inicial e fontes

- `frontend/app/components/CareDashboard.vue`: quatro entradas atuais na lateral.
- `babybuddy/templates/babybuddy/nav-dropdown.html`: grupos clássicos de medidas
  e atividades com permissões; medicação está dentro de atividades.
- `core/templates/core/timer_nav.html`: consulta, início e atalhos de timers.

Essas fontes orientam o inventário; não autorizam copiar automaticamente todos
os comportamentos para a nova lateral.

## Critérios de aceite

- [ ] A ordem corresponde à tabela para um usuário com acesso a todos os itens.
- [ ] Medicações aparece como menu próprio no bloco de cuidados.
- [ ] Desktop e celular compartilham definição e componentes de navegação.
- [ ] Permissões, grupos vazios, item ativo e expansão por teclado são verificados.
- [ ] Textos, ícones e estados são legíveis em todos os temas disponibilizados.
- [ ] Menus, submenus e textos acessíveis são verificados em pt-BR e inglês.
- [ ] Destinos funcionam e o estado da migração de cada fluxo está documentado.
- [ ] Testes unitários passam com cobertura de linhas >=95% no código alterado;
      inspeção visual é registrada separadamente em tasks.md.

## Resultado desta etapa

Ordem implementada nos componentes WorkspaceSidebar/WorkspaceShell e no catálogo Ninja da 009.
Validação e limites registrados em [tasks.md](tasks.md); não confundir navegação com
a entrega de tratamentos/calendário ou de todos os fluxos planejados.
