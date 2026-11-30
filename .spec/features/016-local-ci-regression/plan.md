# 016 — Technical Plan

Reference: [specification](spec.md).

## Proposed solution

Reproduzir `gulp lint` e `gulp coverage` do CI com `uv run`, Node 24 e npm 11.
Usar SQLite em memória para os testes, sem modificar o banco da aplicação.
Aplicar Black e Prettier aos arquivos apontados pelos verificadores existentes.
Caso apareçam falhas funcionais, corrigir na camada responsável e adicionar
regressões com dependências externas isoladas.

A formatação preserva regras de domínio, serviços, integração Django, APIs,
permissões, modelos, migrações e direção das dependências. Não há mudança de
contrato do container nem alteração visual intencional.

## Validation strategy

Executar a suíte Django e o teste isolado definido em `gulpfile.config.js`.
Medir unidades separadamente com `.coveragerc.unit`; conferir também os escopos
específicos de container e deploy. Executar Vitest com cobertura, typecheck e
build do frontend. Registrar comandos, versões e limitações em `tasks.md`.

O Python 3.14 usa forkserver por padrão e Django 5.2 não clona SQLite com esse
método quando `--parallel=4` é forçado. Usar o `--parallel` automático do CI,
que limita a execução a um processo nesse ambiente.

## Diagnóstico e ajustes

Os testes do grupo cuidador ainda esperavam somente as 29 permissões de `core`.
A feature 003 acrescentou quatro permissões de `countdowns`; as expectativas
agora verificam o conjunto exato das duas aplicações e preservam a ausência de
permissões administrativas. O teste do schema OpenAPI passa a incluir a rota
privada de download de anexos da feature 014.

`makemigrations --check --dry-run` também detectou estado desatualizado para as
opções de idioma/fuso e metadados de cinco modelos de `core`. As migrações 0037
e 0043 registram as definições já existentes, sem alterar a lógica dos modelos.
Não executamos migrações sobre banco real. As primeiras execuções que estavam
em andamento quando essas migrações foram criadas ficaram inválidas: testes
que invocam `migrate` dentro de transações tentaram aplicar os arquivos novos.
A validação final começa com o conjunto completo de migrações disponível.

DjLint usa `.gitignore` e exclui `data`; Prettier exclui dados locais e os
artefatos de build/cobertura Nuxt. Os templates e fontes continuam no lint.

A última regressão classificava todo modelo de `core` como registro independente
para webhooks. `TagCategory` organiza tags e `NoteAttachment` pertence à nota;
ambos passam a constar na exclusão explícita, ao lado de tags e percentis. O
teste também garante que nenhum modelo excluído esteja em `WATCHED`, mantendo
os contratos de eventos atuais em vez de criar eventos novos como efeito colateral.

`sqlmigrate babybuddy 0037` e `sqlmigrate core 0043` confirmaram operações
`(no-op)` no SQLite: as migrações apenas atualizam o estado de metadados.
