# 004 — Medication Calendar and Events

- Estado: em implementação; calendário mensal, agenda diária e confirmação disponíveis.
- Criada em: 2026-11-29.
- Atualizada em: 2026-11-29.
- Prioridade: foco atual junto de Medication Treatment Tracking.
- Dependências: [001](../001-ninja-api-foundation/spec.md) para API Ninja e
  [002](../002-medication-treatment-tracking/spec.md) para tratamentos, doses e confirmação.
- Implementação autorizada; eventos próprios acrescentados ao escopo em 29/11/2026.
- Base consultada: `master`, commit `1638cfb02e2681c5a0c2f24fdf8d20048fda995a`,
  com alterações locais preexistentes.

Documentos relacionados: [plano técnico](plan.md) e [tarefas](tasks.md).

## Problema e objetivo

O usuário quer cadastrar um remédio, como administrar, quando dar e até quando,
visualizar as doses no calendário e marcar quais foram dadas, guardando o horário
real. A listagem atual de administrações avulsas não representa esse planejamento.

Esta feature acrescenta o calendário à medicação existente. A feature 002 é dona
do tratamento e da agenda; o calendário apresenta e permite agir sobre as mesmas
doses. Não haverá dois cadastros de remédio nem duas confirmações independentes.

## Fluxo esperado

1. Em **Novo tratamento**, escolher a criança, informar o remédio, quantidade e
   unidade, como dar, frequência/horários, início e término ou uso contínuo.
2. Conferir a prévia das doses e salvar. Usar **Ver no calendário** para abrir o
   período correspondente com criança e tratamento selecionados.
3. Abrir uma ocorrência e conferir o horário previsto e as orientações.
4. Selecionar **Dei agora** e confirmar, ou **Já dei antes** e informar data/hora.
5. Após o servidor salvar, a ocorrência passa a **Dada**, exibindo o horário real.
   O histórico de medicação e a tela Hoje refletem a mesma atualização.

Exemplo de registro, sem recomendação de horário de administração:

| Campo | Valor ilustrativo |
| --- | --- |
| Previsto | 29/11, 14:00 |
| Administrado | 29/11, 14:12 |
| Registrado no sistema | 29/11, 14:15 |
| Apresentação na ocorrência | Dada às 14:12 · prevista para 14:00 |

Ao usar **Dei agora**, o servidor preenche o horário no momento da confirmação.
Se já foi dada, o usuário informa quando ocorreu; não assumir que o horário do
clique ou o previsto seja o horário real de uma administração passada.

## Comportamento atual e fontes

- [Medication](../../../core/models.py) registra uma administração avulsa em `time`,
  com nome, quantidade/unidade, intervalo opcional e notas.
- [MedicationForm](../../../core/forms.py) permite registrar o horário real, mas
  não cadastra um tratamento com ocorrências futuras e data final.
- [Listagem](../../../core/templates/core/medication_list.html),
  [views](../../../core/views.py) e [cartão](../../../dashboard/templates/cards/medication_last.html)
  apresentam registros existentes e o próximo intervalo calculado.
- [Feature 002](../002-medication-treatment-tracking/spec.md) planeja o domínio
  de tratamentos, doses e lembretes, ainda não implementado.
- [API Ninja](../../../api_v2/api.py) é a composição prevista para novas rotas.

Na inspeção do código relevante não foi identificado calendário de doses de
tratamentos. Os ícones de calendário disponíveis não constituem essa funcionalidade.

## Decisões confirmadas e propostas

Confirmado pelo usuário: melhorar medicação usando o plano existente, cadastrar
remédio/frequência/término/modo de administração, ter calendário e marcar doses
dadas com o horário efetivo. Preservar planejamento antes da implementação.

Propostas de interface: visões **Mês**, **Semana**, **Dia** e **Agenda**, começando
pela agenda do dia em celular; filtros por criança, tratamento e situação;
atalhos **Hoje** e **Novo tratamento**. A escolha de biblioteca visual fica para
a implementação, sem dependência comercial presumida.

## Requisitos

| ID | Comportamento esperado |
| --- | --- |
| RF-01 | Mostrar as ocorrências dos tratamentos cadastrados, respeitando início, término, frequência e revisões da feature 002. |
| RF-02 | Navegar por mês, semana, dia e lista de agenda; avançar/voltar período e retornar a Hoje. |
| RF-03 | Filtrar por criança, tratamento e situação, mantendo filtros ao abrir detalhes e voltar. |
| RF-04 | Distinguir prevista/pendente, atrasada sem confirmação, dada, não dada e cancelada, com texto/ícone além de cor. |
| RF-05 | Abrir detalhes com criança, remédio, quantidade/unidade, forma/via, orientações e horários da ocorrência. |
| RF-06 | Confirmar “Dei agora” pelo relógio do servidor ou “Já dei antes” com data/hora explícita, usando o caso de uso de medicação. |
| RF-07 | Mostrar horário real e responsável após confirmação, preservando horário previsto e instante de registro. |
| RF-08 | Registrar “Não dada” explicitamente, sem criar administração fictícia; permitir correções autorizadas e auditadas. |
| RF-09 | Refletir mudanças feitas em Hoje, histórico ou por outro cuidador; conflitos não podem duplicar doses nem sobrescrever dados silenciosamente. |
| RF-10 | Abrir o calendário a partir do tratamento recém-criado; conservar acesso aos registros avulsos existentes. |
| RF-11 | Respeitar permissões, sessão, CSRF, expiração de acesso, fusos e uso em celular/teclado. |
| RF-12 | Consultar janelas finitas com paginação, distinguindo carregamento, erro, resultado vazio e conjunto incompleto. |

## Fonte de verdade e horários

Cada evento de dose corresponde a uma `MedicationDose`; confirmar cria/vincula
um único `Medication`. `taken_at` na API/leitura vem de `Medication.time`,
`scheduled_at` da ocorrência e `recorded_at` do evento de auditoria vigente.
O calendário não persiste um booleano independente de “dada”.

O evento permanece ancorado no horário **previsto**, mesmo depois de administrado
com atraso. O detalhe sempre mostra ambos os horários com data completa quando
forem de dias diferentes. O histórico de administrações continua ordenado pelo
horário real. Isso não gera dois eventos para a mesma dose no calendário.

Registros avulsos antigos podem aparecer como **Administração avulsa**, no horário
real, sem horário previsto inventado ou identificação de tratamento presumida.
Uma administração vinculada é representada somente pela dose correspondente,
evitando duplicação. Registros avulsos usam a tela existente para edição conforme
permissão; não recebem ações para confirmar novamente.

O fuso de exibição deve ficar visível e seguir a preferência do usuário. A agenda
mantém o fuso originalmente cadastrado no tratamento; mudar a visualização não
altera o planejamento. O detalhe mostra também o fuso do tratamento se for diferente.
O limite final do tratamento segue a regra da 002, `[start_at, end_at)`: a prévia
mostra a última ocorrência para deixar claro até quando há doses.

## Estados e interação

- **Pendente:** sem desfecho; horário ainda não passou.
- **Atrasada, sem confirmação:** pendente com horário previsto anterior ao agora
  do servidor. Não implica que o usuário deixou de administrar.
- **Dada:** existe administração vinculada, com data/hora efetivas.
- **Não dada:** decisão explícita do usuário, com ator/data do registro e motivo opcional.
- **Cancelada:** ocorrência retirada por revisão/encerramento do tratamento,
  preservada para consulta, sem botão de confirmar ou lembrete pendente.

Proposta: o calendário padrão oculta canceladas, com filtro para mostrá-las.
As demais situações aparecem por padrão; contagens respeitam os filtros e a janela.
Somente leitura vê os detalhes sem ações de escrita. Cuidadores confirmam conforme
permissão; alteração de tratamento exige autorização específica.

Abrir um evento não marca tomada. A ação de confirmar exige revisão da criança e
da dose selecionada. Para registro anterior, o formulário exige data/hora com
resolução de fuso; rejeita futuro. Uma ocorrência futura selecionada para uma
administração já realizada exige confirmação explícita dessa associação, sem
sugerir que a dose deva ser antecipada. A API também valida esse reconhecimento.

Bloquear botões durante envio, reutilizar a chave de idempotência após timeout e
mostrar **Dada** somente após a resposta persistida. Falha de conexão mantém o
estado pendente de sincronização e orienta recarregar, sem afirmar sucesso offline.
Em conflito, carregar o registro atual e informar quem confirmou e quando.

Correções usam versão e nova ação auditada; não basta desmarcar um checkbox para
apagar o histórico. O horário real pode ser corrigido sem mover a agenda futura.
Receber ou abrir uma notificação também não confirma administração.

## Navegação e acessibilidade

Integrar **Hoje / Calendário / Tratamentos / Histórico** na seção de medicação.
No mês, mostrar resumo por dia e acesso à lista completa; não ocultar doses
excedentes sem indicar “Ver todas”. Semana/dia mostram horários legíveis; agenda
fornece alternativa simples em celular e para navegação por teclado.

Sem depender de arrastar eventos, hover ou cor. Não oferecer arrastar para mudar
horários, pois isso alteraria a agenda. Permitir operar por botões, manter foco ao
fechar o detalhe e anunciar confirmação/erros sem ler toda a grade novamente.
Strings de origem em inglês e traduções em catálogo pt-BR.

Trocar rapidamente de período deve descartar respostas de buscas antigas. Ao
retomar foco, recarregar dados e horário do servidor. Uma atualização concorrente
em outra tela não pode deixar uma confirmação obsoleta sobrescrever o estado salvo.

## Critérios de aceite

- [ ] CA-01 (RF-01/10): criar tratamento com frequência e término mostra exatamente
      suas ocorrências no calendário; nenhuma dose é criada depois do limite final.
- [ ] CA-02 (RF-02/03/12): alternar períodos/visões preserva filtros; todas as doses
      da janela são acessíveis, inclusive dias com muitas ocorrências.
- [ ] CA-03 (RF-04/05): pendente atrasada difere de não dada; detalhe mostra as
      orientações da revisão correta e nenhuma abertura confirma automaticamente.
- [ ] CA-04 (RF-06/07): “Dei agora” salva hora do servidor; “Já dei antes” mantém
      14:00 previsto, 14:12 administrado e 14:15 registrado, sem alterar próximas doses.
- [ ] CA-05 (RF-08/09): repetir requisição ou confirmar em duas abas/cuidadores
      não duplica `Medication`; correção é auditada e conflito mostra o estado atual.
- [ ] CA-06 (RF-01/07/10): confirmação no dia seguinte preserva a ocorrência original;
      administrações avulsas aparecem sem duplicar as vinculadas.
- [ ] CA-07 (RF-11): fusos diferentes, meia-noite e transições de horário local
      produzem janela/horários corretos; data/hora futura de administração é rejeitada.
- [ ] CA-08 (RF-09/11/12): falta de rede, sessão vencida, permissão negada e respostas
      fora de ordem não apresentam confirmação falsa nem dados de outra consulta.
- [ ] CA-09 (RF-02/11): calendário/agenda funcionam em celular, teclado e pt-BR;
      filtros, legendas e ações têm nomes acessíveis.
- [ ] CA-10: unitários cobrem pelo menos 95% das linhas novas/alteradas Python e JS,
      separadamente de integração/E2E; regressões de medicação/Ninja/DRF passam via uv.

## Fora do escopo inicial

Sincronização com Google
Calendar/Outlook, exportação iCalendar, drag-and-drop de prescrições, tomada em lote,
confirmação automática offline, recomendações clínicas e criação de outra agenda
de lembretes. Contagens regressivas da feature 003 permanecem em sua seção própria.

## Decisões e pendências

| Data | Item | Situação |
| --- | --- | --- |
| 2026-11-29 | Remédio, frequência, até quando, como dar e confirmação com horário real | Solicitado pelo usuário |
| 2026-11-29 | Compartilhar agenda e confirmação da feature 002 | Decisão técnica para preservar consistência |
| 2026-11-29 | Mês/semana/dia/agenda, filtros e avulsos | Proposta de interface detalhada nesta especificação |
| 2026-11-29 | Biblioteca visual, limite operacional da janela e paginação | Definir na implementação |

## Resultado desta etapa

Feature especificada e plano de medicação atualizado. Nenhum calendário, modelo,
migration, endpoint ou confirmação de dose foi implementado ou implantado.

## Calendar events — ampliação solicitada em 29/11/2026

O calendário também reúne eventos cadastrados pelo usuário: consulta médica,
exame, retorno ou outro compromisso. O tipo de compromisso é livre; não restringir
o cadastro a eventos médicos. Esta ampliação substitui a exclusão anterior de
compromissos do escopo e mantém a implementação de medicação em andamento.

### Cadastro e uso propostos

- Botão **Novo evento** acessível no calendário, junto de Novo tratamento.
- Criança, título obrigatório, início com data/hora e fuso; término opcional,
  posterior ao início. Local e observações opcionais.
- Exemplo: Consulta pediátrica, criança selecionada, 05/12 às 14h, local e notas.
- Criar, consultar, editar, reagendar e cancelar eventos. Cancelamento não apaga
  o histórico e fica identificado; eventos cancelados podem ser ocultados por filtro.
- Visualizar eventos e doses nas mesmas visões de mês/semana/dia/agenda, com filtro
  **Todos / Doses / Eventos**, além do filtro por criança.
- Eventos simultâneos permanecem acessíveis; eventos que atravessam a meia-noite
  aparecem nos dias correspondentes, mantendo uma única identidade.
- Um evento sem término aparece como compromisso pontual, sem duração inventada.
- Detalhe de compromisso mostra local, horário e notas e oferece Editar/Cancelar.
  Ações de medicação (Dei agora/Não dada) aparecem somente em doses.
- Cadastrar consulta não cria uma administração `Medication`, tratamento ou dose.
  Reagendar/cancelar consulta não modifica a agenda de medicamentos.
- Componentes Nuxt reutilizáveis, ícones semânticos e todos os textos traduzidos,
  inclusive validação, filtros, rótulos acessíveis e estados vazios.

Título, local e observações são dados do usuário e não são traduzidos automaticamente.
A API exige permissões de visualizar/criar/alterar evento e consulta da criança;
a visibilidade de doses continua usando as permissões de medicação. Não conceder
novos privilégios automaticamente aos usuários existentes.

### Critérios adicionais

- [ ] CA-11: cadastrar consulta e evento de outro tipo mostra ambos no período e
      na criança corretos, sem criar `Medication` ou `MedicationDose`.
- [ ] CA-12: editar/reagendar/cancelar evento altera somente o compromisso;
      preservar doses, histórico de medicação e eventos simultâneos.
- [ ] CA-13: filtros por tipo/criança e navegação preservam contexto; término
      opcional, meia-noite e fusos são tratados sem duplicação de eventos.
- [ ] CA-14: permissões, conflito de edição, validações, traduções e layout móvel
      são verificados, com cobertura unitária mínima de 95% no código alterado.

Recorrência, eventos de dia inteiro e lembretes específicos de compromissos ainda
não foram definidos. O Web Push já planejado para doses permanece no escopo de
medicação; não presumir inscrição automática em notificações de consultas.


## Upcoming care — entrega incremental

Pedido de 29/11/2026: a Visão geral mostra eventos e doses dos próximos três
dias. Janela adotada: [agora, agora + 72 horas), calculada no servidor. O seletor
de criança filtra ambas as listas; sem seleção, reúne as crianças acessíveis.
Itens ordenados por horário, com nome, criança, data/hora localizada e detalhes.
Atualização ao trocar criança, atualizar painel, retomar foco e a cada minuto.
O histórico continua separado: registros avulsos não viram tratamentos.

Implementado: cadastro/edição/cancelamento de eventos (título, criança, início,
fim opcional, local e notas), cadastro/edição/encerramento de tratamentos
(nome, quantidade/unidade, instruções, início/fim, intervalo OU horários diários
e fuso), menus e inclusão rápida na interface Nuxt. Formulários reutilizam
controles de criança, data/hora e botões de escolha existentes.

A listagem mostra previsões calculadas, não confirma administrações. Confirmação
de tomada, persistência/auditoria de desfechos, prévia antes de salvar, notificações
push e grade mensal/semanal/diária ainda pertencem às etapas pendentes de 002/004.
O cadastro de eventos neste incremento usa o editor compartilhado e permissões
próprias mais core.view_child; controle de versão concorrente ainda não foi entregue.
Não marcar a feature completa com base no resumo de 72 horas.


## Calendar and dose confirmation — decisões atuais de 29/11/2026

- Calendário fica imediatamente após Visão geral na lateral, com grade mensal
  de seis semanas, navegação anterior/próximo/Hoje e agenda completa do dia selecionado.
  Exibe eventos e doses reais dos tratamentos; dias vizinhos ao mês também carregam.
- Evento com duração aparece em todos os dias atravessados, com fim exclusivo.
  Filtro de criança, datas no fuso ativo e permissões são aplicados no servidor.
- Visão geral: eventos continuam nas próximas 72h; medicações passam a mostrar
  somente o dia local atual, inclusive doses ainda não registradas mais cedo.
- Medicações: próxima agenda de três dias locais, Novo tratamento, acesso aos
  tratamentos e aba Histórico. Remover bloco/atalho de registro avulso antigo;
  manter os registros antigos no histórico e preservar endpoints legados.
- Cada dose mostra Dei agora / Já dei antes, tanto no calendário quanto nas
  listas de medicação e na Visão geral. Confirmar salva o horário real em Medication,
  vincula à ocorrência prevista, registra responsável/instante e mostra Dada.
- Administração antecipada é identificada no formulário de confirmação e exige
  intenção explícita no contrato; nunca aceitar horário real futuro. Confirmar uma
  dose não reprograma as próximas. Após timeout, retry reutiliza a mesma chave.
- Confirmação duplicada ou tratamento alterado gera conflito; não sobrescreve
  o registro. Encerrar/editar o tratamento não remove confirmações existentes
  da projeção do calendário. Exclusão de registros vinculados é protegida.
- Foto, nome e nascimento passam ao seletor de criança compartilhado no topo;
  remover o cartão duplicado da Visão geral. Manter acesso ao perfil no seletor.

Esta entrega inclui mês e agenda diária, não grade semanal, desfecho Não dada,
correções auditadas de desfechos, revisão completa de prescrições ou push.
Esses itens continuam pendentes nas especificações; não são requisito implícito
para considerar atendidas as alterações de interface pedidas nesta rodada.
