# 002 — Plano técnico

Referência: [Medication Treatment Tracking](spec.md).

## Evolução do módulo existente

Manter `core.Medication` como registro canônico de administração. Acrescentar
tratamento, revisões de agenda e ocorrências previstas ao domínio existente.
Reutilizar templates, navegação, permissões Django e relatórios do Baby Buddy.
Não criar um aplicativo independente com outro histórico de medicações.

Organização sugerida, a validar durante a implementação:

| Local | Responsabilidade |
| --- | --- |
| `core/models.py` e migrations | Novas entidades ORM e vínculo com `Medication` |
| `core/medications/domain/` | Cálculo puro de agenda, estados e progresso, sem HTTP/ORM |
| `core/medications/application/` | Casos de uso, autorização e coordenação transacional |
| `core/medications/infrastructure/` | Queries, persistência, fila de lembretes e adaptador Web Push |
| `api_v2/medications.py` e schemas | Routers Ninja tipados chamando os casos de uso |
| `core/forms.py`, views e templates | Interface integrada ao módulo existente |
| `core/management/commands/` | Comando de geração e despacho periódico |
| `babybuddy/static_src/` e arquivos coletados | Inscrição push, service worker e interação da interface |

Dependência principal: apresentação → aplicação → regras de domínio. Infraestrutura
implementa os pontos de acesso exigidos pelos casos de uso. Usar ORM e transações
Django onde necessários, sem wrappers genéricos ou interfaces sem utilidade real.
Não executar envio de rede em `save()` ou sinais de modelo.

## Modelo de dados proposto

| Entidade | Dados e invariantes |
| --- | --- |
| `MedicationTreatment` | Criança, situação, criador e datas de auditoria; identidade estável do tratamento |
| `MedicationScheduleRevision` | Nome, dosagem informada, quantidade decimal/unidade, via, instruções, frequência, horários, início/término, fuso e vigência; preservar revisões usadas no histórico |
| `MedicationDose` | Tratamento/revisão, horário previsto, desfecho explícito e vínculo opcional único com `Medication`; unicidade da ocorrência |
| `MedicationDoseEvent` | Correções e transições com usuário, instante e valores anteriores/novos; histórico de auditoria |
| `PushSubscription` | Usuário, endpoint, chaves públicas de assinatura, dispositivo e estado; nunca expor a inscrição de outro usuário |
| `MedicationReminderPreference` | Opt-in por usuário, tratamento e dispositivo |
| `MedicationReminderDelivery` | Ocorrência, inscrição, tentativas, vencimento, estado e lease; unicidade lógica por dose/dispositivo/tipo de lembrete |

`PushSubscription` e o transporte/fila devem ser reconciliados com o app
`notifications` proposto na [feature 003](../003-countdown-activities/plan.md).
São componentes compartilhados, não tabelas ou service workers duplicados por
feature. O domínio de medicação mantém somente agenda, preferências e regras próprias.

Usar `Decimal` na agenda; o `Medication.dosage` legado é `FloatField`. Antes de
implementar, definir e testar a ponte de representação sem migração silenciosa do
contrato DRF. Não ampliar a lista de unidades nem converter unidades implicitamente.

Para evitar duas fontes de verdade, a condição tomada é derivada da administração
vinculada. Sem vínculo, a ocorrência é pendente ou explicitamente não tomada.
Atraso é calculado a partir do relógio e do horário previsto, não persistido como
um estado que exige reescrita contínua.

Histórico legado permanece sem tratamento associado. Migrations aditivas não
inventam prescrições, usuários responsáveis ou horários futuros para registros antigos.

## Agenda

Implementar função pura que recebe revisão, janela temporal e fuso e devolve
ocorrências previstas. Relógio é argumento/dependência injetada. Validar frequência,
extremos da janela, duração finita e lista de horários antes de persistir.

Usar horizonte configurável e consultas paginadas para não materializar uso contínuo
infinitamente. No cadastro, materializar a janela inicial em transação; um comando
periódico estende o horizonte. Consultas podem reconciliar lacunas, mas lembretes
não dependem de alguém abrir a página. Contagens totais de tratamentos finitos vêm
da regra de agenda, não somente da janela já materializada.

`UniqueConstraint` protege contra geração repetida. Revisões aplicam-se a um ponto
futuro explícito, cancelando apenas ocorrências futuras substituíveis e preservando
as já resolvidas. Distinguir fim temporal, encerramento manual e resolução das doses.

## Administração e compatibilidade

O caso de uso de confirmar dose verifica permissões, revisão da ocorrência e
estado atual dentro de `transaction.atomic()`. Grava o `Medication`, vincula-o à
dose e registra a ação. Usar idempotência e atualização condicional compatíveis
com SQLite e PostgreSQL; não depender apenas de `select_for_update()` no SQLite.

Escritas equivalentes repetidas retornam o resultado existente; decisões conflitantes
retornam 409 com o estado atual para atualização da tela. Falha em qualquer etapa
reverte todas as alterações. O frontend não marca sucesso antes da resposta.

### Horário real e contrato de confirmação

`scheduled_at` permanece na ocorrência; `taken_at` na leitura é um alias de
`Medication.time`; `recorded_at` e ator pertencem ao evento de auditoria da ação.
Adicionar `request_id` único por usuário/ação e versão da ocorrência no caso de uso.
Resolver o horário de “agora” uma única vez, com relógio injetado, e persistir o
resultado na mesma transação do vínculo. Retry com a mesma chave e payload retorna
o resultado original; payload divergente ou versão concorrente retorna 409.

Schema de escrita de tomada distingue `time_mode=now` e `time_mode=explicit`.
`now` não aceita horário fornecido; `explicit` exige datetime com offset e rejeita
valor futuro. `not_taken` não aceita `taken_at`. Corrigir resultado é ação explícita
com nova chave/versão; nunca transformar um retry em correção. Retornar ID da
administração, versão e todos os horários persistidos para a UI.

Quando `taken_at < scheduled_at`, exigir reconhecimento explícito de que a
administração corresponde à ocorrência futura selecionada, validado no caso de
uso e na API. Isso registra a associação escolhida sem recomendar antecipação.

O calendário e Hoje chamam esse mesmo caso de uso, pela mesma rota de outcome.
Não adicionar endpoint de “marcar evento” que atualize um segundo estado de tomada.

Inventariar e cobrir as escritas existentes: formulário, DRF, admin, importação,
exclusões em lote e cascata. Mudanças de `time`/`dosage` na administração vinculada
refletem o registro real, nunca a prescrição. A desvinculação por exclusão retira a
condição de tomada e gera auditoria. Preservar a integridade também fora da nova API.
Sinais podem registrar a invalidação/auditoria, sem executar casos de uso recursivos
ou I/O externo. Restringir `QuerySet.update()` em dados vinculados quando contornar
essas invariantes; documentar e testar os caminhos de importação.

Atualizar o cartão de medicação para obter o próximo horário da agenda quando há
vínculo; registros avulsos mantêm o cálculo atual. Administração agendada cria
apenas um evento de medicação existente e aparece uma única vez nos relatórios.
Qualquer novo tipo público de webhook precisa de contrato e teste próprios.

## API Ninja proposta

Todas as rotas abaixo são novas e ficam sob `/api/v2/`. Os nomes são propostas
de contrato; não foram implementados.

| Método e caminho relativo | Finalidade |
| --- | --- |
| `POST medication-treatments/preview/` | Validar e visualizar agenda sem persistir |
| `GET/POST medication-treatments/` | Listar por criança e criar tratamento |
| `GET medication-treatments/{id}/` | Dados, revisão atual e resumo |
| `POST medication-treatments/{id}/revisions/` | Alterar orientações/agenda com vigência explícita |
| `POST medication-treatments/{id}/end/` | Encerrar sem apagar histórico |
| `GET medication-doses/` | Agenda por criança, período e situação, paginada |
| `GET medication-doses/{id}/` | Ocorrência e instruções históricas |
| `PUT medication-doses/{id}/outcome/` | Registrar ou corrigir tomada/não tomada, com controle de versão |
| `GET/PUT medication-treatments/{id}/reminders/` | Preferência do próprio usuário para o tratamento |
| `GET push/public-key/` | Chave pública VAPID para usuário autenticado |
| `POST push/subscriptions/` | Inscrever dispositivo do usuário autenticado |
| `DELETE push/subscriptions/{id}/` | Revogar inscrição própria |

Definir schemas de leitura/escrita separados; usar datas ISO 8601 com offset,
erros de campo, 401/403, 404 e 409 documentados. Limitar tamanho das consultas e
inscrições. Sessão Django, CSRF e expiração de acesso precisam de testes efetivos;
nenhum endpoint clínico será público. O cliente não escolhe o dono da inscrição.

Ampliar os testes de schema da base Ninja: o teste atual espera somente health.
Preservar suas verificações de independência do DRF ao acrescentar novos paths.

## Integração com Medication Calendar

A [feature 004](../004-medication-calendar/plan.md) apresenta as ocorrências desta
feature em mês, semana, dia e agenda. A agenda e a confirmação continuam sob a
responsabilidade de medicação; o calendário não é um segundo agendador.

Expor consulta de janela limitada com criança, tratamento, situação e fuso de
exibição. Antes de responder, a aplicação garante a materialização idempotente das
ocorrências da janela usando o gerador desta feature; essa reconciliação interna
não confirma doses nem dispara lembretes. GET de calendário exige autorização antes
de materializar. Grandes consultas são paginadas/limitadas, nunca truncadas silenciosamente.

O horizonte periódico dos lembretes não limita o mês que o usuário pode consultar.
Uso contínuo gera somente a janela solicitada, nunca todas as doses futuras.
Manter IDs estáveis para a mesma ocorrência e cancelar explicitamente as substituídas
por revisões. A consulta inclui os snapshots de orientações usados por cada dose.

Em leitura, derivar `taken_at` da administração vinculada e `recorded_at` do evento
de confirmação/correção vigente. Expor versão para detecção de alterações simultâneas.
Remoções ou alterações pelas entradas legadas invalidam essa projeção imediatamente;
não manter cache do calendário como fonte de verdade.

## Web Push e processo periódico

Usar Web Push padrão com VAPID, service worker e inscrição por dispositivo.
Selecionar a biblioteca Python compatível e mantida durante a implementação;
registrar a dependência via uv. Guardar chave privada em configuração de ambiente,
nunca na especificação, bundle, resposta HTTP ou repositório.

O comando proposto é `uv run python manage.py dispatch_medication_reminders`;
um modo contínuo pode acrescentar `--every`. Ele deve gerar ocorrências necessárias,
reconciliar a fila e despachar os lembretes vencidos. A gestão desse processo pelo
ambiente de implantação é parte da entrega operacional, não um timer no navegador.
Não reutilizar a fila de webhooks como se ela já fosse um agendador de doses.

Fluxo planejado:

```mermaid
flowchart LR
    Treatment[Tratamento e revisão] --> Schedule[Gerar ocorrências]
    Schedule --> Queue[Fila persistente]
    Queue --> Worker[Processo de envio]
    Worker --> Provider[Serviço Web Push]
    Provider --> SW[Service worker]
    SW --> Notification[Notificação no dispositivo]
    Notification --> Dose[Tela da dose com autenticação]
```

Reivindicar entregas por lease/atualização condicional com recuperação após crash,
compatível com SQLite. Não manter transação aberta durante a chamada de rede.
Revalidar permissões, opt-in e estado imediatamente antes do envio. Uma confirmação
simultânea pode ocorrer após essa verificação; a mensagem é genérica e sua abertura
sempre consulta o estado atual, sem afirmar que a dose continua pendente.

Persistir tentativas e backoff limitado; tratar 404/410 do provedor desativando a
inscrição, e 429/5xx como falhas temporárias conforme resposta e vencimento. Usar
identificador estável/tag por ocorrência para reduzir repetição visual. Timeout
após aceitação pelo provedor pode causar repetição; não prometer exactly-once.

Janela inicial sugerida para revisão: validade até o menor valor entre próximo
horário previsto e `scheduled_at + 1 hora`. Isso controla apenas notificação antiga,
nunca o prazo para tomar medicamento. Não ativar repetição periódica de alertas por padrão.
Mostrar falhas e última execução do processo, sem conteúdo clínico nos logs.

O service worker deve ser servido no escopo correto da instalação, inclusive com
`SUB_PATH`, com tipo de conteúdo adequado e atualização de cache controlada.
Preservar o manifest existente e não armazenar respostas autenticadas em cache
offline. Validar destinos push aceitos para impedir chamadas a endereços internos
ou URLs arbitrárias e não seguir redirecionamentos de envio.

## Compatibilidade do navegador

Detectar APIs disponíveis e permissão em tempo de execução. Solicitar consentimento
por botão; oferecer instrução específica para instalar na tela inicial em iOS/iPadOS
quando necessário. Sem suporte/permissão, a agenda continua funcionando e informa
que os lembretes daquele dispositivo não estão ativos.

Fontes técnicas consultadas em 2026-11-29:

- [MDN — Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API): recebimento por service worker sem página ativa.
- [MDN — push event](https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerGlobalScope/push_event): contexto seguro e evento de recebimento.
- [WebKit — Web Push](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/): fluxo na tela inicial e solicitação por interação do usuário.
- [MDN — applicationServerKey](https://developer.mozilla.org/en-US/docs/Web/API/PushSubscriptionOptions/applicationServerKey): chave pública da aplicação na inscrição.

Essas fontes orientam a implementação; o suporte nos dispositivos reais precisa
de teste com página fechada. Não confundir API de notificação em primeiro plano
com entrega Web Push em segundo plano.

## Validação e cobertura

Testes unitários com relógio fixo, repositórios/fila fake e transporte push mockado:
agenda por intervalo e horários, meia-noite, fim exclusivo, fusos/DST, estados,
progresso, revisão, autorização, idempotência, montagem da mensagem e retries.
Testar JavaScript com mocks de `Notification`, `PushManager`, service worker e rede.

Cobrir “agora” com relógio injetado, horário explícito anterior, rejeição de futuro,
retry após timeout sem mudança do horário, ações concorrentes de cuidadores e
confirmação através do calendário. Verificar os três horários e troca de dia/fuso.

Medir cobertura unitária de pelo menos 95% do código novo/alterado, incluindo
frontend quando houver lógica executável. Ampliar `.coveragerc.unit` para os módulos
Python acrescentados e configurar medição separada para JavaScript. Incluir arquivos
não executados; não usar resultados de integração para preencher a meta unitária.

Integrações separadas verificam migrations, constraints, transações/concorrência,
registros vinculados, autorização real/CSRF, DRF legado, admin/importação e filas.
Usar banco de teste e transporte push fake. Regressões cobrem dashboard, relatórios,
API e a funcionalidade de medicação existente.

Validação em navegador verifica celular/desktop, teclado, tradução, permissão
negada, inscrição revogada, página fechada, clique com sessão vencida e retorno
da rede. Usar ambiente de teste controlado e dispositivos definidos para entrega.

## Ordem de implementação e operação

1. Resolver definições operacionais e preparar dependências/comandos uv.
2. Implementar regras puras com testes, modelos e migrations aditivas.
3. Implementar casos de uso e integração com a administração existente.
4. Criar API Ninja e testes de contratos/permissões.
5. Evoluir as telas existentes e corrigir traduções de medicação; entregar os
   contratos de consulta/confirmação usados pela feature 004.
6. Implementar inscrições, service worker, outbox e processo de lembretes.
7. Validar cobertura, regressões, navegação e Web Push em dispositivo real.
8. Documentar variáveis, HTTPS, processo supervisionado, recuperação e limites.

Antes da implantação, preparar backup e estratégia de retorno que preserve os
novos dados. Desligar o worker e o opt-in interrompe os lembretes sem apagar
tratamentos ou histórico. Não usar rollback destrutivo de migrations como rotina.

O contêiner atual da VM não tem uv, conforme informado pelo usuário. Comandos de
desenvolvimento e testes permanecem via uv; o guia operacional da imagem deve usar
`python manage.py ...` com o ambiente Django/banco do serviço, sem exigir instalação
implícita de uv na VM.


## Atualização: frontend Nuxt

A migração 009 deve projetar Medicações para Hoje, Calendário, Tratamentos e
Histórico, com componentes Vue reutilizáveis e contratos Ninja. Essa direção
substitui as propostas de templates Django/Bootstrap acima. Registro avulso é
preservado como ação secundária; não será a única tela de medicação. O usuário
autorizou iniciar a evolução da medicação durante a migração em 29/11/2026.

## Interval units — implementação

MedicationTreatmentForm expõe interval_value (decimal) e interval_unit (radio),
reutilizando FormField e os controles de escolha do frontend. O formulário converte
para interval_minutes antes da validação de agenda e persistência. Exige minutos
inteiros positivos, dentro do limite do IntegerField. Campo legado permanece aceito
para consumidores anteriores, mas oculto na projeção; campos novos têm precedência
quando enviados. Nenhuma alteração no modelo, API de horários ou frontend executável.
Catálogo gettext traduz rótulos, opções e erros. Testes isolam ORM; integração cobre
criação/edição, leitura do formulário, validação e persistência de horas/minutos.
