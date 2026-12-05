# 056 — Simultaneous Pumping

- Status: in progress
- Created: 2026-12-05
- Authorization: usuário autorizou implementar no Android e no backend.

## Problem and objective

Durante uma mamada, registrar opcionalmente extração no outro peito com lado,
método ativo/passivo e volume mL. A feature051 planejou este caso junto com
transições automáticas de timers; este incremento implementa somente a extração.

## Contract and decisions

FeedingForm/v2 recebe simultaneous_pumping, pumping_side, pumping_method e
pumping_amount_ml. Campos omitidos preservam extração existente; false explícito
remove a extração associada, exigindo delete_pumping. Escolha de lado deve ser
oposta à mamada unilateral; Ambos aceita lado explícito, sem inferir por last_breast.
Quantidade positiva e finita, sem default de método. Rascunho pertence ao cliente.

Pumping.feeding é OneToOne opcional. Gravar mamada, tags, extração e consumir timer
ocorre na mesma transação existente do formulário. Falhas revertem tudo. Atualizar
usa o mesmo Pumping; unicidade do vínculo impede dois registros para a mesma mamada.
Sem timer de extração, nova extração é pontual no fim da mamada (start=end).
Editar uma extração existente conserva seu horário; não estima sua duração.
Excluir mamada preserva extração como registro independente (SET_NULL).

Pumping existente usa quantidades sem unidade canônica explícita. Novas extrações
associadas são marcadas amount_unit=ml; valores antigos não são reinterpretados.
Feeding.amount continua vazio durante amamentação. O volume existe uma única vez
em Pumping, preservando agregações existentes de extração, separado da ingestão.

Autorização exige view_pumping e add/change/delete conforme a ação, além da
permissão da mamada. Formulário expõe campos desabilitados quando indisponíveis;
histórico da mamada só inclui extração com view_pumping. Model valida vínculo,
criança, lado, método e unidade também ao editar a extração separadamente.

## Acceptance criteria

- [ ] Lados esquerdo/direito, métodos ativo/passivo, mL e Ambos preservados.
- [ ] Ausência opcional, cliente antigo e volume de alimentação preservados.
- [ ] Falha/sem permissão não salva metade da operação nem perde timer.
- [ ] Edição não duplica; histórico e leitura refletem dados confirmados.
- [ ] Unidades >=95% no código novo/alterado; integrações separadas.
- [ ] Contrato HTTP real consumido pelo Flutter em banco sintético Jatobá.

## Outcome

Sem implantação em produção nesta etapa. Não inclui transições automáticas de
sono/fralda, alteração de tratamentos ou avaliação clínica.

Clientes DRF antigos continuam podendo editar notas/tags de registros associados;
alterações em criança, horários, método ou volume exigem o formulário v2 de
amamentação. Isso evita apagar a divisão por lado ao editar um total legado.

Implementação e validação automatizada concluídas: unidades com100% no código novo,
integrações SQLite/PostgreSQL e contrato HTTP Flutter aprovados. Implantação da API
e validação visual no Android continuam pendentes; detalhes em tasks.md.
