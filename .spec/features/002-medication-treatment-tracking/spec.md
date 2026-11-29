# 002 — Medication Treatment Tracking

- Estado: em implementação.
- Criada em: 2026-11-29.
- Atualizada em: 2026-11-29.
- Prioridade: foco atual junto de [Medication Calendar](../004-medication-calendar/spec.md); Countdown Activities permanece planejada.
- Dependência: `001-ninja-api-foundation`, base técnica já criada.
- Implementação autorizada em 29/11/2026; planejamento anterior preservado como histórico.

Documentos: [plano técnico](plan.md) e [tarefas](tasks.md).

## Objetivo

Ampliar a funcionalidade de medicação existente no Baby Buddy para cadastrar um
tratamento, gerar suas doses previstas, acompanhar a administração no calendário
e enviar lembretes por Web Push, inclusive com a página fechada. O cadastro reúne
qual remédio, quantidade/unidade, como administrar, frequência, início e até quando
dar. O calendário é especificado na feature [004](../004-medication-calendar/spec.md).

O sistema organiza as orientações cadastradas. Não calcula prescrições, converte
concentração em dose, recomenda compensar doses ou muda horários por causa de
atrasos. Alterações nas orientações dependem de ação explícita do usuário autorizado.

## O que já existe

`core.Medication` representa uma administração já realizada: criança, nome,
quantidade (`dosage`), unidade, horário, intervalo opcional e observações. O
`next_dose_time` atual soma o intervalo ao horário efetivamente registrado;
isso não representa uma agenda completa de tratamento.

Há formulário, listagem, API DRF, cartão no dashboard, relatórios e importação/
exportação. A nova feature deve reutilizar esses registros, evitando um segundo
histórico de doses tomadas.

Fontes locais:

- [Modelo existente](../../../core/models.py), classe `Medication`.
- [Formulário](../../../core/forms.py), classe `MedicationForm`.
- [Views](../../../core/views.py) e [rotas](../../../core/urls.py).
- [Serializer DRF](../../../api/serializers.py), classe `MedicationSerializer`.
- [Cartão](../../../dashboard/templates/cards/medication_last.html).
- [Relatórios](../../../reports/graphs/medication_frequency.py).
- [Permissões dos cuidadores](../../../core/apps.py).

Na interface atual, o acesso é **Atividades → Medication**, em `/medication/`,
com inclusão em `/medication/add/`. A navegação depende das permissões. O catálogo
[pt-BR](../../../locale/pt_BR/LC_MESSAGES/django.po) contém traduções de medicação
incompletas ou marcadas como `fuzzy`; revisar essas entradas faz parte desta feature.
O código local não comprova qual versão está instalada no ambiente do usuário.

## Decisões confirmadas

- Planejar primeiro; não implementar nesta etapa.
- Usar a medicação existente como base, preservando o histórico.
- Cadastrar remédio, frequência, término e modo de administração e visualizar as
  doses no calendário, com confirmação individual e horário real em que foram dadas.
- Enviar lembretes no navegador/celular por Web Push, mesmo com a página fechada.
- Novos endpoints usam Django Ninja em `/api/v2/`; o DRF existente permanece.
- Código e nomes de features em inglês; interface traduzível para pt-BR.
- Arquitetura limpa com padrões Django, comandos via uv e cobertura unitária
  mínima de 95% do código novo ou alterado.

## Requisitos

| ID | Comportamento esperado |
| --- | --- |
| RF-01 | Associar o tratamento a uma criança existente, mantendo o contexto do Baby Buddy. |
| RF-02 | Cadastrar nome, dosagem/concentração informada, quantidade e unidade por administração, forma/via e orientações. |
| RF-03 | Escolher exatamente uma frequência: intervalo de horas ou horários específicos diários. |
| RF-04 | Informar início com data, hora e fuso do tratamento. |
| RF-05 | Escolher duração determinada, com término explícito, ou uso contínuo sem data final. |
| RF-06 | Gerar automaticamente a agenda e apresentar uma prévia antes de salvar. |
| RF-07 | Exibir doses do dia, atrasadas ainda pendentes e próximo horário previsto. |
| RF-08 | Registrar cada dose como tomada ou não tomada, com usuário, horário do registro e horário real quando tomada. |
| RF-09 | Identificar atraso sem transformar ausência de registro em confirmação de não administração. |
| RF-10 | Exibir progresso, contagens e tempo restante para tratamentos finitos; usar indicadores por período no uso contínuo. |
| RF-11 | Enviar Web Push nos horários previstos aos usuários/dispositivos inscritos e autorizados. |
| RF-12 | Manter interface limpa, responsiva, acessível e integrada ao menu de medicação existente. |
| RF-13 | Preservar histórico e orientações originais quando uma dose atrasar, não for tomada ou for corrigida. |
| RF-14 | Reutilizar `Medication` para doses tomadas, sem duplicação nos relatórios e no histórico. |
| RF-15 | Disponibilizar tratamentos e doses à feature Medication Calendar, mantendo uma única agenda e um único desfecho por ocorrência. |
| RF-16 | Ao confirmar “Dei agora”, registrar o horário do servidor; permitir “Já dei antes” com data/hora informada, mantendo separados o horário previsto, o administrado e o do registro. |

## Cadastro e validações

- A dosagem/concentração prescrita pode ser registrada como texto, por exemplo a
  informação da embalagem. Quantidade por administração é um número decimal
  positivo com unidade explícita. São informações distintas, sem conversão automática.
- A quantidade/unidade deve corresponder à dose realmente registrada. Não presumir
  unidades ou converter `mg`, `ml`, gotas e comprimidos entre si.
- Forma/via e orientações são fornecidas pelo usuário, sem recomendações geradas.
- Frequência por intervalo aceita um número positivo de horas com precisão definida
  em minutos. A interface mostra o intervalo efetivo antes da confirmação.
- Horários específicos são uma lista não vazia, sem duplicatas, no fuso do tratamento.
- Tratamento finito exige `end_at > start_at`; contínuo não possui `end_at`.
- A proposta inicial usa data e hora de término explícitas. Um atalho por quantidade
  de dias só deve ser incluído com a regra de término visível na prévia.
- Início no passado é permitido, mas não marca doses retroativas como tomadas nem
  dispara uma sequência de lembretes antigos ao concluir o cadastro.

## Agenda e estados das doses

As regras a seguir são propostas de comportamento para a implementação.

- Intervalos: `start_at + n × interval`, usando tempo decorrido em UTC. A primeira
  ocorrência é o início informado; as seguintes não dependem do horário real da dose anterior.
- Horários específicos: gerar os horários locais selecionados a partir do início,
  sem inserir doses anteriores a ele. O limite final é exclusivo: `[start_at, end_at)`.
- O fuso fica gravado no tratamento. Alterar preferências do usuário ou abrir em
  outro dispositivo não muda a agenda. Exibir o fuso e a data de forma inequívoca.
- Horários locais ambíguos ou inexistentes por mudança de fuso/horário de verão
  exigem resolução explícita; não deslocar uma dose silenciosamente. O sistema
  deve indicar a ocorrência que precisa de revisão.
- Gerar ocorrências de forma idempotente, inclusive após reiniciar o processo ou
  consultar a agenda várias vezes. Tratamentos contínuos usam janela móvel finita.
- `pending`: dose ainda sem registro; `taken`: existe administração vinculada;
  `not_taken`: usuário registrou explicitamente que ela não foi tomada.
- `overdue` é uma condição calculada: dose pendente com `scheduled_at < now`.
  Não equivale a `not_taken`. Ocorrências canceladas não recebem lembretes.
- Tomar uma dose atrasada registra o horário real, preservando o previsto e as
  doses seguintes. Não criar compensação, dose extra ou mudança de intervalo.
- Não tomada pode ter motivo opcional. Correções são explícitas, autorizadas e
  auditadas. Nenhuma atualização otimista deve esconder erro de persistência.
- Duplo toque, repetição de requisição ou dois cuidadores simultâneos não podem
  criar duas administrações para a mesma ocorrência. Conflitos distintos são informados.
- Encerrar um tratamento interrompe apenas ocorrências futuras ainda pendentes;
  não apaga doses tomadas ou não tomadas.

## Confirmação e horário real da administração

O horário previsto (`scheduled_at`) pertence à ocorrência da agenda. O horário
real (`taken_at`) é o `Medication.time` da administração vinculada. O instante de
registro (`recorded_at`) é gerado pelo servidor na auditoria; não confundir os três.
Não duplicar `taken_at` como campo editável independente da administração.

Fluxo proposto para confirmar, tanto em Hoje quanto no calendário:

1. Abrir a dose e conferir criança, remédio, quantidade/unidade, horário previsto
   e orientações da revisão correspondente.
2. **Dei agora:** após a confirmação explícita, o servidor define `Medication.time`
   com seu horário atual. Abrir o diálogo ou a notificação não confirma a dose.
3. **Já dei antes:** informar data, hora e fuso efetivos; rejeitar horário futuro,
   ausente ou local ambíguo/inexistente sem resolução. Não usar o horário previsto
   como substituto silencioso do horário real.
4. Salvar administração, vínculo e auditoria atomicamente e devolver o horário
   efetivamente persistido. Atualizar Hoje, calendário, histórico e próximo lembrete.

Exemplo exclusivamente de registro: previsto **14:00**, administrado **14:12**,
registrado **14:15**. Esses valores permanecem distintos; os próximos horários da
agenda continuam como cadastrados. Nenhuma recomendação de antecipar, atrasar ou
compensar dose é inferida. Uma confirmação antecipada exige revisar explicitamente
a ocorrência selecionada; a aplicação registra o informado sem orientar a conduta.

“Dei agora” recebe uma chave de idempotência da ação: repetir após timeout retorna
o primeiro registro e seu horário, sem gravar outro “agora”. Dois cuidadores com
ações diferentes recebem o estado atual e conflito quando tentam resolver a mesma
dose. Correção posterior exige permissão, versão e trilha de auditoria.

**Não dada** é uma escolha explícita, sem `taken_at` ou `Medication` fictício.
Não confirmar mantém a dose pendente, eventualmente atrasada. Registrar tomada no
dia seguinte preserva a ocorrência original; guardar a data completa, não só a hora.

## Progresso e próximo horário

Para tratamento finito, mostrar separadamente: doses tomadas, não tomadas,
pendentes e atrasadas, além do total previsto. O progresso de administração é
`taken_count / planned_count × 100`; não tomadas não contam como tomadas.
Quando o período termina, não preencher artificialmente o progresso como 100%.
Uma agenda sem ocorrências válidas deve ser rejeitada no cadastro finito.

Tempo restante: exibir data/hora final e diferença positiva até o término. Se
mostrado em dias, usar arredondamento para cima de blocos de 24 horas e explicitar
isso no rótulo/ajuda; no último dia, mostrar também horas restantes. Depois do
término, o restante é zero. Antes do início, mostrar “Não iniciado”.

Uso contínuo não possui percentual global ou dias restantes: mostrar “Uso contínuo”
e contagens do período selecionado. “Próxima dose” é a primeira ocorrência futura
pendente; atrasadas aparecem em uma seção própria. Sem futura ocorrência, mostrar
“Nenhuma dose futura programada”, mesmo que ainda haja atrasadas.

## Histórico existente e alterações

Marcar uma ocorrência como tomada cria exatamente um `core.Medication` vinculado,
na mesma transação da confirmação. Assim, histórico, cartão e relatórios existentes
continuam vendo a administração. Doses pendentes ou não tomadas não criam esse registro.

Registros avulsos antigos continuam válidos. Não inferir tratamentos a partir do
nome do medicamento nem vincular administrações antigas automaticamente. Não
preencher `next_dose_interval` com uma prescrição inferida: o próximo horário de
tratamentos agendados vem da agenda, não de `taken_at + interval`.

Edição ou exclusão de uma administração vinculada, inclusive por formulário, DRF,
admin ou importação, deve manter a agenda consistente e registrar a correção.
Alterar a administração não muda a prescrição. Excluir a administração retira a
confirmação de tomada, deixando a ocorrência pendente até nova decisão explícita.

Mudanças nas orientações/agenda criam uma revisão com vigência explícita; preservam
ocorrências históricas e suas instruções. A prévia identifica futuras ocorrências
que serão substituídas. Nunca recalcular automaticamente o passado.

## Interface proposta

Integrar a seção existente de medicação com quatro áreas: **Hoje**, **Calendário**,
**Tratamentos** e **Histórico**. A apresentação e navegação do calendário pertencem
à [feature 004](../004-medication-calendar/spec.md). Manter o acesso ao registro
avulso e tornar “Novo tratamento” visível.

Cadastro em três passos curtos: medicamento e orientações; frequência e duração;
prévia da agenda e lembretes. A criança atual pode vir selecionada, mas permanece visível.

“Hoje” lista doses em ordem de horário, com nome, quantidade/unidade, via e situação.
Destacar atrasadas com texto e ícone, além de cor. Ações “Dei agora”, “Já dei antes”
e “Não dada” ficam acessíveis no celular, com conferência da dose antes de salvar.
Após salvar o tratamento, oferecer “Ver no calendário”, levando ao início e
mantendo os filtros de criança e tratamento.

Não depender de hover ou cor para comunicar estado. Prever teclado, leitores de
tela, foco visível, mensagens por campo, listas vazias, carregamento, conflito e
falha de conexão. Em telas estreitas, usar cartões sem rolagem horizontal. Não
confirmar doses offline como se estivessem salvas no servidor.

## Lembretes confirmados: Web Push

O usuário opta por receber lembretes por tratamento e dispositivo. A permissão do
navegador é solicitada após uma ação explícita, com estados claros para autorizado,
negado, indisponível ou inscrição expirada. Não enviar a todos os cuidadores por padrão.

Um processo no servidor agenda os envios; o service worker recebe e apresenta a
notificação sem depender da página aberta. Produção requer HTTPS. Em iPhone/iPad,
o fluxo deve orientar a instalação na tela inicial quando exigida pelo ambiente.
Fontes: [Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API) e
[WebKit](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/).

A notificação usa texto genérico por padrão, sem nome da criança, medicamento ou
dosagem na tela bloqueada. Ao tocar, abre a dose no sistema e exige sessão válida.
Não registrar “tomada” pelo recebimento, pela abertura ou pela entrega da notificação.

Revalidar dose pendente, tratamento ativo, consentimento e acesso do usuário antes
do envio. Interromper envios a contas inativas ou vencidas. Doses resolvidas e
ocorrências substituídas não devem continuar na fila.

Falhas temporárias podem gerar novas tentativas limitadas. Evitar duplicatas por
dose/dispositivo; não prometer entrega exatamente uma vez. Uma janela de validade
impede que notificações antigas apareçam como se fossem pontuais. Atrasadas continuam
visíveis no sistema mesmo quando o lembrete expira.

Não é possível garantir horário exato de exibição no dispositivo: conectividade,
permissões e políticas do sistema operacional interferem. A implementação deve
medir atraso do agendador e diferenciar envio aceito pelo provedor de exibição/leitura.

## Permissões propostas

Manter o alcance atual da instância por criança, sem inventar isolamento entre famílias.
Contas de leitura apenas consultam dados autorizados. Cuidadores podem consultar
tratamentos e registrar doses conforme permissões, mas não recebem automaticamente
permissão para alterar orientações ou encerrar tratamentos. Administradores gerenciam
essas permissões. Cada usuário gerencia apenas suas próprias inscrições push.

## Critérios de aceite

- [ ] CA-01: cadastro válido persiste todos os campos e mostra prévia coerente; dados inválidos não criam tratamento parcial.
- [ ] CA-02: intervalo e horários fixos geram ocorrências corretas, sem duplicatas e respeitando início, término e fuso.
- [ ] CA-03: “Hoje”, atrasadas e próxima dose apresentam resultados consistentes ao atravessar a meia-noite.
- [ ] CA-04: tomada cria um único registro `Medication`; não tomada não cria administração; repetição e concorrência não duplicam.
- [ ] CA-05: registrar atraso ou não tomada mantém os próximos horários e todas as orientações intactos.
- [ ] CA-06: progresso finito e uso contínuo seguem suas regras, inclusive após término e correções.
- [ ] CA-07: editar/excluir registro vinculado pelos caminhos existentes não deixa confirmação divergente na agenda.
- [ ] CA-08: navegador compatível e autorizado recebe Web Push com a página fechada; negar permissão não impede o acompanhamento.
- [ ] CA-09: reinício, falha temporária, assinatura expirada e duas instâncias do worker não geram envio descontrolado ou confirmações falsas.
- [ ] CA-10: permissões de leitura, cuidador, administração e contas vencidas são respeitadas na UI, na API e nos envios.
- [ ] CA-11: interface funciona em celular e desktop, com teclado, mensagens claras e traduções de medicação corrigidas.
- [ ] CA-12: testes unitários com mocks/fakes atingem pelo menos 95% do código novo/alterado; integrações e regressões passam separadamente via uv.
- [ ] CA-13 (RF-15): cadastrar um tratamento disponibiliza suas doses ao calendário
      sem criar outra agenda; confirmar em qualquer tela atualiza o mesmo registro.
- [ ] CA-14 (RF-16): previsto 14:00, administrado 14:12 e registrado 14:15 ficam
      distintos; “Dei agora” repetido mantém o horário original, e horário futuro
      informado é rejeitado sem persistência parcial.

## Fora do escopo inicial

Prescrição automática, interação medicamentosa, cálculo clínico de dose, controle
de estoque, receitas digitais, WhatsApp/SMS/e-mail, aplicativo nativo e administração
automática offline. Pausas, desmame e calendários com doses variáveis exigem especificação própria.

## Pontos a confirmar antes da implantação

- Navegadores/dispositivos reais e endereço HTTPS da instalação.
- Forma de executar continuamente o agendador e guardar as chaves VAPID.
- Janela de validade/repetição dos lembretes e meta operacional de atraso do envio.
- Matriz final de permissões e unidades adicionais além das já suportadas.

Esses pontos não impedem o planejamento, mas devem ser resolvidos antes de considerar
a implementação e a entrega operacional concluídas.

## Resultado desta etapa

Especificação e plano registrados. Nenhum código funcional, migration, serviço de
notificação ou alteração na interface foi implementado nesta etapa.

## Interval units — 29/11/2026

No cadastro e edição, informar o valor do intervalo e escolher **Minutes** ou
**Hours** por botões de opção. Horas é a escolha inicial para novos tratamentos.
Aceitar horas fracionárias quando equivalerem a minutos inteiros (1,5 h = 90 min).
Intervalos existentes divisíveis por 60 são apresentados em horas; os demais
permanecem em minutos. A troca de unidade aplica a nova unidade ao valor digitado.
Persistência e gerador continuam usando interval_minutes; sem migration de dados.
Horários diários continuam alternativos ao intervalo, sem permitir ambos.

## Optional treatment instructions — 29/11/2026

Modo de uso e orientações é opcional no cadastro e edição. Ausência ou texto vazio
não impede salvar um tratamento válido. Orientações existentes são preservadas.
O resumo de doses não inclui separador vazio quando não houver orientações.
