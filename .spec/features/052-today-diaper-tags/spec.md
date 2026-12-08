# 052 — Today Diaper Tags

- Status: implemented locally — connected visual verification pending
- Created: 2026-12-04
- Updated: 2026-12-04

Documents: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and objective

O usuário relatou ausência de tags para fraldas no Hoje do app. Permitir
selecioná-las no próprio cartão de registro rápido, sem abrir outro editor.
Implementação autorizada em 2026-12-04, com cinco tags mais usadas e busca.

## Current behavior and sources

Inspeção estática do checkout irmão `../babybuddy-for-android`:
`mobile/lib/features/care/care_screen.dart`, método `diaperCard()`, oferece
conteúdo, cor, pomada e notas, sem seletor de tags. `entryCard()` já apresenta
chips quando `entry.tags` contém dados. Não houve verificação visual nesta etapa.
Feature 026 documenta escolhas diretas e tags no fluxo de fraldas da plataforma.

## Scope and requirements

- Adicionar seleção opcional de tags ao cartão de fraldas no Hoje do Android.
- Mostrar as cinco tags com maior quantidade de associações a trocas de fralda
  salvas na instância, considerando todas as crianças e todo o histórico.
  Desempatar pelo nome; tags sem uso completam as cinco opções disponíveis.
- Buscar no catálogo completo permitido para fraldas, sem requisição por tecla,
  ignorando caixa, espaços externos e acentos. Preservar tags selecionadas visíveis.
- Reutilizar catálogo, categorias e componentes existentes; oferecer escolhas
  visíveis e seleção múltipla, com estado selecionado claro e remoção simples.
- Preservar os controles de conteúdo, cor, pomada, notas e o botão de salvar.
- Enviar e persistir tags junto com a troca; exibi-las no histórico e na edição.
- Preservar seleção no rascunho quando houver erro; limpar após salvar com
  sucesso sem transportar acidentalmente tags para outra criança ou troca.
- Respeitar permissões e contratos existentes; carregar tags sem bloquear o
  registro sem tags. Não apagar silenciosamente uma seleção em falha de envio.
- Localizar textos e acessibilidade, respeitar temas claro/escuro e telas estreitas.
- Não incluir criação de categorias nem reformulação geral do Hoje neste escopo.

## Acceptance criteria

- [ ] Selecionar duas tags no Hoje, salvar a fralda e reabrir confirma ambas.
- [ ] Remover uma seleção antes de salvar persiste somente a tag restante.
- [ ] Salvar sem tags mantém o fluxo rápido atual.
- [ ] Erro de gravação preserva campos e tags; sucesso inicia novo rascunho limpo.
- [ ] Trocar de criança não transfere seleção indevidamente.
- [ ] Catálogo vazio, carregamento, falha e permissão negada têm estados claros.
- [ ] Testes unitários cobrem pelo menos 95% das linhas de produção alteradas;
      integração e verificação visual são registradas separadamente.

## Decisions and open questions

Verificar os seletores já disponíveis no app e a representação de tags no
rascunho/payload antes da implementação. Comparar visualmente com a plataforma.
O servidor acrescenta `usage_count` às sugestões do formulário existente;
servidores antigos permitem seleção/busca, mas não fornecem frequência real.

## Outcome

Implementação entregue nos checkouts de servidor e Android, com testes e
cobertura aprovados e APK de teste compilado no Jatobá. Evidências em tasks.md.
Verificação visual conectada/aparelho pendente; não publicada ou implantada.
