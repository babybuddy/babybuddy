# Technical Plan

Modelo Food com nome normalizado único e relação ManyToMany de Feeding. Formulário
Django compartilhado resolve/cria alimentos na transação de salvamento existente;
projeção Ninja usa campo especializado reutilizando seletor de itens do frontend.
Permissão de editar alimentação autoriza selecionar/criar itens no contexto da
refeição, sem nova API pública. Nenhuma alteração dos tipos persistidos anteriores.
Testes unitários com ORM falso, integração de persistência, browser e cobertura >=95%.

Ranking puro em core.food_ranking; agregações ORM por criança em core.food_queries. O formulário compartilha catálogo completo e favoritos em campos separados. Ninja publica quick_options aditivo; FoodPortions usa combobox com filtro local sem acentos e navegação por teclado. Notas pertencem à porção e têm validação de formulário, modelo e constraint de banco.
