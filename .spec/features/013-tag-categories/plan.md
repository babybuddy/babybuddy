# Tag Categories — Plan

Modelo core.TagCategory com nome único e JSON de identificadores de formulários;
lista vazia representa todos. FK opcional em Tag usa SET_NULL. Migration aditiva.
Formulário Django valida escolhas e reutiliza a projeção de formulários Ninja.
A projeção filtra sugestões pelo modelo do formulário; regra de elegibilidade
independente do transporte. Sugestões ganham campos opcionais de categoria.
Frontend reutiliza CRUD, navegação e novo componente de múltipla escolha; TagPicker
agrupa sugestões sem esconder etiquetas selecionadas. Catálogo Django traduz textos.

Testar regras/formulários com ORM mockado, componente Vue com callbacks controlados,
integração real de CRUD, permissões e delete. Medir cobertura unitária separada.
