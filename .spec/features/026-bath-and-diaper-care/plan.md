# 026 — Technical Plan

Bath em core, ModelForm compartilhado pelos clientes, migração aditiva preservando
SQLite/PostgreSQL. Tags internas permitem reutilizar projeção/histórico existente,
mas não aparecem no formulário. rash_cream nullable preserva passado desconhecido;
formulário com TypedChoiceField e validação explícita. DRF existente recebe campo
opcional sem trocar rotas; novos recursos reutilizam CRUD Ninja /api/v2/workspace/.
Resumo dedicado /api/v2/baths/summary/ usa serviço independente de HTTP, consulta
último registro completo, permissões e relógio do servidor.

Nuxt usa editor/histórico compartilhados e ícone Bath; novo painel simples na visão
geral. Flutter usa tela própria de banho, relógio e notas opcionais, sem mudar CareKind
ou armazenamentos antigos. Campo de pomada só é enviado quando suportado pelo servidor;
se escolhido Sim sem suporte, informar e preservar rascunho, sem descartar informação.

Validar migração aditiva em SQLite existente, unidade com ORM/relógio/rede/armazenamento
simulados, integração de permissões/CRUD, componentes web e widgets Android; verificar
prévia claro/escuro e assinatura do APK. Não usar dados da família nos testes de escrita.
