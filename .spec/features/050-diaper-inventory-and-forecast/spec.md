# 050 — Diaper Inventory and Forecast

- Status: implemented locally — deployment and device validation pending
- Created: 2026-12-04
- Code reference: 6f027a34 (existing unrelated changes preserved)

## Objective and scope

Integrar tamanhos, histórico, estoque por criança/tamanho, reposições, correções,
baixa/restorno automático e previsão às trocas existentes. Resumo na tela de
fraldas e perfil; alertas na interface, Web Push e Android, conforme solicitação.
Não alterar o banco familiar durante desenvolvimento; validação em banco isolado.

## Requirements

- Identificadores estáveis `size_01` a `size_07`; catálogo brasileiro RN, RN+, P,
  M, G, XG, XXG. Rótulos regionais separados da identidade. Não inventar equivalência
  numérica estrangeira: fallback traduzido e indicação de classificação brasileira;
  mapeamentos futuros devem identificar fabricante/linha e fonte.
- Perfil relacionado à criança com tamanho atual, antecedência do alerta e histórico.
- Estoques simultâneos; movimentos auditáveis, transacionais, sem baixa duplicada em
  edições. Exclusão restaura exatamente o tamanho originalmente debitado.
- Ativação é explícita; dados antigos não diminuem o estoque inicial. Trocas anteriores
  à ativação continuam disponíveis para a média. Estoque insuficiente não impede
  registrar cuidados: saldo contábil negativo fica visível para reconciliação;
  quantidade disponível e autonomia são limitadas a zero.
- Média usa trocas de todos os tamanhos da mesma criança. Autonomia usa exclusivamente
  saldo do tamanho atual; trocar tamanho não agrega estoques nem altera baixas antigas.
- Autenticação de sessão e permissões Django explícitas; leitura exige visualizar
  criança e trocas; configuração exige alterar criança; estoque exige alterar troca.
- Janela de até 14 dias civis completos no fuso ativo, excluindo dia inicial parcial
  do primeiro registro. Mínimo de 3 dias e 12 registros,
  caso contrário não apresentar data/autonomia como previsão. Dias vazios entram
  no denominador como zero, assumindo registros completos por decisão do usuário.
- Alertas configuráveis em dias, esgotado independente de amostra; recalcular após
  registros/estoque/configuração e periodicamente, evitando notificações repetidas.

## Method and evidence

Análise descritiva de logística, sem interpretação clínica, população/faixa etária
restrita apenas às crianças cadastradas, unidades fraldas/dia e dias. Não há método
OMS específico identificado para previsão de estoque doméstico de fraldas; não
atribuir janela, mínimo ou limiar à OMS. Idade corrigida e postura não se aplicam.
Média aritmética: soma das contagens diárias / número de dias observados;
autonomia = max(saldo atual, 0) / média; término = agora + autonomia em dias de 24h.
Não remover outliers nem registros; excluir apenas horários fora da janela.
Sem previsão com média nula ou amostra insuficiente. Por decisão explícita do usuário, assumir dados completos e não exibir advertências
sobre completude ou detalhes da amostragem. Sem base mínima, mostrar somente “—”.

Fontes verificadas em 2026-12-04:

- NIST Dataplot, MEAN, referência online sem versão explícita:
  https://www.itl.nist.gov/div898/software/dataplot/refman2/ch2/mean.pdf
  define média como soma das observações dividida pela quantidade.
- Pampers US, guia de tamanhos (guia comercial, não norma universal):
  https://www.pampers.com/en-us/baby/diapering/article/diaper-size-and-weight-chart
  tabela específica do fabricante; não fundamenta equivalência universal com Brasil.

## Acceptance criteria

- [x] Perfil, histórico e sete tamanhos disponíveis, sem cadastro manual.
- [x] Adição/correção, baixa e restorno funcionam em web e APIs existentes.
- [ ] Concorrência, rollback, edição e exclusão não duplicam movimentos.
- [x] Previsão ignora estoques de outros tamanhos sem exibir detalhes de amostragem.
- [x] Resumo localizado, responsivo, com estados vazio/erro/esgotado/baixo.
- [ ] Alertas interface/Web Push/Android, deduplicação e permissões verificados.
- [x] Testes unitários >=95% no código alterado; integração separada.
- [x] Verificação visual clássica/Nuxt e documentação registradas em tasks.md.

## Clarifications — 2026-12-04

Usuário determinou: assumir dados completos, esconder detalhes da janela/mínimos
na interface. Alerta Android persistente: entrou em baixo/esgotado, permanece até
reposição manual suficiente do tamanho atual; mudança da média não o apaga.
Reposição de outro tamanho não resolve. Mudança explícita do tamanho passa a
avaliar exclusivamente o novo tamanho. Correção positiva equivale à reposição.

## Outcome

Implementação local e documentação entregues. Integração no save e pre_delete
transacionais preserva clientes existentes; configuração inicial não altera
registros históricos. Alertas duráveis por episódio, Web Push com deduplicação e
Android com Alertas de Hoje/notificações existentes e recuperação periódica sem
widget obrigatório. Evidências e limites em tasks.md. SQLite e PostgreSQL 18,
incluindo concorrência, validados. Produção, entrega física Android e Web Push
externo ainda não validados.

## Follow-up — 2026-12-04

A [feature055](../055-early-diaper-forecast/spec.md) substitui a janela14dias e
mínimo3dias/12registros: pedido final é usar até7dias disponíveis, começando na
primeira troca. Média permanece global por criança, independente do tamanho;
trocarP/M altera somente o saldo usado na autonomia. Implementação/validação da
nova regra não equivalem à sua implantação em produção.
