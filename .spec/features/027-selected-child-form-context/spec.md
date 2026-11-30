# 027 — Selected Child Form Context

Status: completed — Jatobá preview. Created: 2026-11-30.

Remover o seletor repetido de criança dos formulários da nova web, usando a seleção
no cabeçalho. Abrange todos os recursos do editor compartilhado; contagens e atividades
personalizadas já usam o contexto do topo. Contratos de API e clientes Android intactos.

Novo registro: seleção do topo define child e mudanças não apagam os demais campos.
Sem seleção, campo obrigatório impede envio e orienta selecionar no topo; associações
opcionais continuam aceitando vazio. Erros do campo oculto permanecem visíveis.
Registros existentes e conversões de timer com criança definida preservam vínculo:
ao carregar, sincronizar cabeçalho; ao mudar filtro depois, mostrar aviso de vínculo
original sem transferir o registro silenciosamente. Detalhes de leitura mantêm criança.

Critérios: testes de payload/rascunhos/erros/timers/permissões, cobertura unitária >=95%
do comportamento novo ou alterado; navegador em desktop/mobile e claro/escuro.
