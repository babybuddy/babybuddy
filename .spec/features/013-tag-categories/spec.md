# 013 — Tag Categories

Estado: implementada e validada localmente; implantação pendente. Criada em 2026-11-30.

Categorias cadastráveis organizam etiquetas e definem os formulários onde aparecem.
Uma categoria pode habilitar vários formulários ou todos. Etiquetas sem categoria
continuam gerais. Alterar categoria/escopo nunca remove associações existentes;
excluir categoria mantém suas etiquetas sem categoria. Categorias e etiquetas usam
permissões Django próprias e os endpoints Ninja de recursos existentes.

Cadastro da categoria: nome e Usar nos formulários, com opções visíveis. Cadastro
da etiqueta: categoria opcional. Botões de seleção agrupados por categoria,
limitados aos formulários habilitados; etiquetas já selecionadas sempre visíveis.
Classificação é organização de sugestões, não uma restrição de acesso ou alteração
das APIs legadas. Nenhuma categoria é inferida de nomes de etiquetas existentes.

Aceite: CRUD/permissões, validação de escopo, preservação de vínculos e exclusão,
i18n, testes unitários >=95% do código novo, testes de integração separados.
