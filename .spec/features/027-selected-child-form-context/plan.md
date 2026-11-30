# 027 — Technical Plan

DataForm recebe contexto opcional childId e preserveChild: omite apresentação do
campo child, mantém valores e validação, atualiza somente a associação de novos registros.
RecordEditor define vínculo preservado e emite contexto do registro ao carregar;
WorkspaceShell mantém seletor superior como origem da seleção. Não alterar schemas,
models, persistência ou regras Django; catálogos traduzem mensagens adicionais.
Testar componente compartilhado com rede simulada e unitários de integração entre
componentes, incluindo opções ausentes, campos disabled e falhas de API.
