# 052 — Technical Plan

Reference: [specification](spec.md).

## Proposed solution

Inspecionar instruções e especificações do repositório Android antes de editar
código. Reutilizar o seletor de tags existente na apresentação, o estado de
rascunho na camada de cuidado e o cliente de API na fronteira de persistência.
O cartão não deve construir requisições ou duplicar regras de catálogo.

Verificar carregamento das opções, identificadores aceitos e serialização no
save de fraldas. Priorizar contrato atual; qualquer endpoint novo deve usar
Django Ninja em `/api/v2/`, autorização explícita e serviço compartilhado.
Não presumir necessidade de migração: tags já existem no domínio.

Decisão implementada: manter endpoint de formulário existente, acrescentando
`usage_count` ao schema de sugestões. O helper de infraestrutura agrega usos
em registros de fralda, e o app ordena por frequência/nome. O catálogo completo
continua disponível para pesquisa local; não usar histórico paginado do cliente
para estimar frequência. Não houve criação de endpoint ou migração.

## Implementation sequence

1. Comparar formulário da plataforma e Hoje no navegador/app; mapear seletor,
   rascunho, catálogo, permissões e payload existentes.
2. Integrar seleção opcional e estado do rascunho ao cartão e ao salvamento.
3. Testar persistência, reabertura, falhas e separação por criança.
4. Verificar apresentação, atualizar documentos e registrar evidências.

## Validation strategy

Testes unitários de estado/serialização e widgets, com fakes de rede e catálogo,
cobrem seleção, remoção, ausência, falha, sucesso e mudança de criança. Medir
todos os arquivos de produção alterados, incluindo linhas não executadas, com
mínimo de 95% de cobertura unitária, sem usar integração para completar a meta.
Definir comandos concretos após identificar a suíte e registrar em tasks.md.

Executar builds e testes Android em Docker no Jatobá, conforme convenção do
projeto. Comandos de projeto passam por `uv run`. Validar integração de API
separadamente; conferir Hoje e histórico em claro/escuro, tela estreita,
carregamento, erro e seleção. Nenhum build prova correção visual.

## Risks and follow-ups

Evitar seleção perdida em erro e reaproveitamento involuntário no próximo
registro. Não alterar tags fora do contexto de fralda nem expandir a mudança
para outros cartões sem solicitação.
