# 016 — Local CI Regression

- Status: completed locally
- Created: 2026-11-30
- Code reference: PR babybuddy/babybuddy#1202 at `1396a410`; local `e70685fd`

Related documents: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and objective

Reproduzir os testes locais e corrigir as falhas da PR 1202. O checkout local
contém adicionalmente a correção de diagnóstico do deploy da feature 015.

## Scope and requirements

- Corrigir os erros de formatação apontados pelos checks do CI.
- Executar regressões Django, testes unitários e cobertura, testes Nuxt,
  verificação de tipos e build com as dependências travadas.
- Preservar contratos públicos, dados existentes e a correção local de deploy.
- Não alterar comportamento apenas para satisfazer testes.

## Acceptance criteria

- [x] Lint e regressões locais passam.
- [x] Cobertura unitária e resultados são registrados separadamente da integração.
- [x] Falhas comportamentais corrigidas possuem testes de regressão e cobertura de 95%.

## Outcome

Validação concluída: 743 testes Django e 90 testes frontend passaram, assim como lint, typecheck, build e verificação de migrações. Corrigidas cinco expectativas de testes desatualizadas e a formatação exigida pelo CI. Detalhes e limitações em [tasks.md](tasks.md). Publicação na master do fork e atualização da PR 1202 autorizadas pelo usuário após a validação. Nenhum deploy manual faz parte desta entrega.
