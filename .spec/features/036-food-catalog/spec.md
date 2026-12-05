# Food Catalog

Status: completed locally; production release pending.

Trocar somente o rótulo Solid food por Food (Comida), preservando o identificador
`solid food` nos dados e contratos existentes. Permitir escolher vários alimentos
anteriores e cadastrar novos ao registrar comida. Catálogo reutilizado entre
refeições; normalização evita duplicatas por caixa e espaços. Exibir nomes no
histórico, card e PDF. Sem inferência de alergias.

Referências solicitadas: https://github.com/babybuddy/babybuddy/issues/79,
https://github.com/babybuddy/babybuddy/issues/929,
https://github.com/babybuddy/babybuddy/issues/1032. Consultadas em 2026-11-30;
solicitam catálogo configurável, entrada com sugestões e refeições identificadas.

Refinamento: lista de porções, cada uma com alimento, quantidade e unidade. Valores
canônicos separados por item (litros/gramas). Comida permite parent fed/self fed;
fórmula e fortificado permitem bottle; leite materno permite left/right/both breasts.
Peito não usa quantidade. Alimentos anteriores permanecem reutilizáveis.

Cada porção aceita nota opcional de 1 a 5, registrada por refeição/criança.
O acesso rápido apresenta no máximo cinco alimentos já usados pela criança:
70% da frequência normalizada pelo alimento mais usado e 30% da média das notas
normalizada por cinco. Empates usam frequência e nome. Itens sem uso não entram
nos atalhos, mas permanecem disponíveis no catálogo pesquisável.
A busca encontra trechos em qualquer posição, ignorando caixa e acentos. Sem
correspondência, Adicionar alimento inclui o novo nome; o catálogo é persistido
ao salvar a refeição. Itens já selecionados não podem ser duplicados.
