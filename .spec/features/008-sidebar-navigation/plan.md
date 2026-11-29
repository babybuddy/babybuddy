# 008 — Technical Plan

Referência: [especificação](spec.md).

## Solução proposta

Extrair a definição de navegação de CareDashboard para uma estrutura compartilhada
de itens e grupos, na ordem da spec. Separar a seleção de itens permitidos da
renderização. Componentes reutilizáveis de lateral, grupo e item devem atender
desktop e celular; CareDashboard permanece responsável pela composição da tela.

Antes de implementar, mapear submenus, destinos e permissões nas rotas existentes.
Registrar quais destinos pertencem ao Nuxt e quais dependem de migração. Não
confundir reorganização dos menus com entrega dos fluxos planejados.

## Responsabilidades e contratos

A apresentação consome metadados e permissões, sem incorporar regras de negócio
dos cuidados. A autorização continua exigida no servidor: ocultar um item não
substitui a verificação Django. Caso faltem metadados na API, definir contrato
tipado em Django Ninja sob `/api/v2/` antes de implementá-lo. Preservar rotas DRF
e modelos existentes. Nenhuma migration é prevista para organizar a lateral.

Rótulos de origem em inglês e traduções nos catálogos Django. Reutilizar ícones,
tokens de tema e componentes; evitar menus duplicados por dispositivo ou tema.

## Validação futura

Testes unitários determinísticos para ordem, permissões, grupos vazios, seleção
e expansão. Medir todos os módulos/componentes novos ou alterados, incluindo
código não executado, com mínimo de 95% de linhas via `uv run`. Usar mocks nas
fronteiras HTTP/sessão, mantendo real a lógica de navegação.

Se houver mudança de contrato, adicionar integração Django de autenticação,
autorização e compatibilidade. Conferir visualmente todas as telas afetadas,
desktop/celular, temas, foco, hover e estados ativos. Registrar evidências em
[tasks.md](tasks.md). A etapa inicial validou documentos; implementação e verificações posteriores estão vinculadas à 009.
