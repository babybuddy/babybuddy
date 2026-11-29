# 004 — Plano técnico

Referência: [Medication Calendar](spec.md).

## Solução e responsabilidades

O calendário é uma apresentação e consulta do domínio de medicação da
[feature 002](../002-medication-treatment-tracking/plan.md). Não persistir cópias de doses ou de seus estados em um modelo de calendário.
Eventos próprios usam uma entidade separada conforme ampliação abaixo. Uma projeção de
leitura monta eventos a partir de `MedicationDose` e administrações avulsas.

| Camada | Responsabilidade proposta |
| --- | --- |
| `core/medications/domain/` | Agenda e regras de desfecho existentes no plano 002; janela e conversão de instantes testáveis |
| `core/medications/application/` | Consulta autorizada, materialização limitada e confirmação compartilhada |
| `core/medications/infrastructure/` | Queries ORM, filtros, paginação, joins e exclusão de avulsos já vinculados |
| `api_v2/medication_calendar.py` e schemas | Projeção tipada do calendário em `/api/v2/` |
| Views/templates de medicação | Página protegida, filtros, detalhes e formulários |
| `core/static_src/` | Renderização do calendário/agenda, navegação e submissão dos desfechos |

Dependências: views/routers → casos de uso → regras; adaptadores de ORM e relógio
nas fronteiras explícitas. A biblioteca visual, se usada, só recebe eventos e
devolve intenções; não calcula prescrições nem determina o horário salvo.

## Consulta e consistência

Receber janela `[from, to)`, fuso IANA de exibição, criança, tratamento, situação
e cursor. Propor limite inicial de 62 dias por requisição para cobrir grades mensais;
validar limite antes de consultar/gerar e permitir navegar sem limitar a duração
total do tratamento. Rejeitar janela invertida, fuso inválido e filtros não autorizados.

Converter os limites de dias locais para instantes UTC separadamente; um dia não
é obrigatoriamente um bloco de 24 horas. Ordenar de forma estável por instante e
identidade do evento. Não considerar apenas o número do dia ou hora sem data/fuso.

Garantir materialização idempotente das ocorrências na janela através da 002 após
autorizar o acesso. A operação interna usa gerador e constraints compartilhados;
não registra tomada nem envia push por alguém navegar. Em indisponibilidade, retornar
erro claro; não responder mês vazio como se a agenda não existisse. A leitura deve
refletir uma revisão coerente; mudança concorrente exige refresh/retry controlado.

Projetar cada dose pelo horário previsto. Incluir snapshots do tratamento/revisão,
status derivado, horário real da administração vinculada, auditoria e versão.
Projeções de avulsos têm tipo e ID distintos e somente horário real. Excluir da
consulta de avulsos todo `Medication` já vinculado a uma ocorrência, mesmo se o
horário real cair em outra janela. O histórico existente continua sendo a visão
completa por data de administração; o calendário organiza doses pela previsão.

Paginar sem truncar silenciosamente. Um mês pode carregar resumos diários e buscar
lista de um dia ao abrir; informar explicitamente paginação e completude. Totais
devem usar os mesmos filtros e critérios de status, sem ocultar registros não
carregados. Se o conjunto mudar durante a paginação, reiniciar a leitura em vez de
misturar revisões como uma captura consistente. Não usar cache como fonte de verdade.

## Contrato Ninja proposto

Composição em `api_v2/api.py`, prefixo `/api/v2/`, namespace `api-v2` e sessão Django.
Todos os endpoints de dados exigem autenticação, permissão de leitura de medicação
e acesso não vencido. Preservar rotas DRF em `/api/`.

| Método e caminho relativo | Responsabilidade |
| --- | --- |
| `GET medication-calendar/` | Eventos e contagens da janela, filtros, cursor, fuso e `server_now` |
| `GET medication-doses/{id}/` | Detalhe da ocorrência, reutilizado da 002 |
| `PUT medication-doses/{id}/outcome/` | Confirmar/corrigir desfecho, reutilizado da 002 |

Evento de leitura proposto: `id` tipado (`dose:<id>` ou `administration:<id>`),
`kind`, criança, tratamento/revisão quando existentes, `scheduled_at`, `taken_at`,
`recorded_at`, nome, quantidade/unidade, forma/via, orientações, status, responsável,
versão e ações permitidas. Expor somente o necessário; autorização real permanece
no backend, mesmo que a UI esconda ações. Não retornar credenciais ou dados de push.

Responder com datas ISO 8601 e offsets; cliente não fornece o ator ou `recorded_at`.
Erros 401/403/404/409/422 seguem o domínio. Cancelar ocorrência pela revisão de
tratamento é diferente de marcar não dada; manter as operações separadas.

## Confirmar sem duplicar

Ao abrir detalhe, buscar estado atual e versão. Na ação **Dei agora**, enviar
`outcome=taken`, `time_mode=now`, chave de idempotência e versão; nenhum horário
do relógio do navegador determina o registro. **Já dei antes** envia
`time_mode=explicit` e datetime com offset. Confirmação de associação a ocorrência
futura, quando aplicável, deve ser explícita e validada também no caso de uso.

Usar o mesmo serviço de confirmação da 002: uma transação cria `Medication`,
vincula ocorrência e registra auditoria. Retry com mesma chave retorna o horário
original. Ações diferentes concorrentes exigem reavaliar a versão atual, sem
sobrescrever silenciosamente o horário de outro cuidador.

O frontend conserva a chave em retry enquanto não sabe o resultado. Somente a
resposta persistida atualiza o evento para dada. Um 409 recarrega o detalhe; um
erro de rede oferece consulta/retry, sem confirmar offline. Nunca refazer “Dei
agora” automaticamente com outra chave após timeout. Não alterar as doses seguintes.

Atualizações por Hoje, legado/admin/importação e calendário devem passar pela
consistência prevista na 002. Recarregar janela e detalhe após mutação; ao voltar
ao foco e em polling moderado, buscar versões atuais. Tratar respostas antigas
com cancelamento/identificador de consulta, preservando os filtros vigentes.

## UI, integração e biblioteca

Adicionar rota web e entrada Calendário na seção de medicação. Integrar o botão
Ver no calendário ao cadastro de tratamento. Preservar formulário avulso e sua
rota; não obrigar converter histórico antigo para usar o calendário.

Escolher biblioteca somente após verificar compatibilidade com JS/Bootstrap,
licença, suporte a mês/semana/dia, teclado, celular e i18n. Alternativa simples
de agenda deve funcionar mesmo quando a grade não for adequada. Não escolher
dependência paga nem instalar pacote nesta etapa documental.

O componente visual consome timestamps tipados e labels traduzidos; todos os
textos de origem em inglês, com pt-BR nos catálogos. Mensagens de status não
dependem só de cor. Foco retorna ao evento ao fechar detalhe; confirmação e erros
são anunciados sem tornar toda a grade uma região viva ruidosa. Desabilitar drag
e resize para não reprogramar tratamentos acidentalmente.

Respeitar `SUB_PATH`, usar URLs resolvidas pelo Django e manter CSRF nas mutações.
Não guardar respostas de medicação em cache público/service worker. Lembretes
continuam sob a 002 e infraestrutura compartilhada com 003; navegar no calendário
não cria outro worker ou mecanismo de notificações.

## Impactos e sequência

1. Entregar contratos de tratamento, ocorrência e confirmação da 002, com os três
   horários e idempotência; preservar os registros atuais.
2. Implementar query/projeção do calendário e unitários com fake de repositório/relógio.
3. Criar endpoint Ninja e testes de autenticação/permissões/contrato.
4. Implementar navegação, visões, filtros e detalhe, com testes JS determinísticos.
5. Integrar confirmação/correção compartilhadas e cenários concorrentes.
6. Localizar, validar celular/teclado, reconstruir estáticos e rodar regressões.

Não há nova tabela de eventos nesta proposta. Índices/consultas adicionais devem
ser justificados e migrados se necessários. Históricos, relatórios e exportação
legados continuam lendo `Medication`; a projeção não cria exportação nem webhooks
novos. Desativar a página permite reversão da apresentação sem apagar tratamentos.

## Validação e cobertura

Unitários Python: gerador real com relógio fixo, fakes nas fronteiras de banco;
limites/fusos, filtros, paginação, snapshots, status, joins projetados e deduplicação
de avulsos/vinculados. Testar routers/schemas leves, autorização e mapeamento de erros
sem substituir as regras sob teste. Testes com ORM real ficam na suíte de integração.

Unitários JS: DOM, rede, relógio e biblioteca visual substituídos nas fronteiras;
validar navegação, filtros, janela local, resumo/listagem completa, três horários,
submissão e retry da mesma chave, conflito, offline, respostas fora de ordem e foco.
Cobrir explicitamente o formulário que rejeita futuro e o modo agora sem horário do cliente.

Ampliar `.coveragerc.unit` e o escopo JS: todos os arquivos novos e linhas alteradas,
inclusive código não importado pelos testes. Python e JS devem atingir 95% de
cobertura unitária de linhas separadamente. Registrar comandos reais via `uv run`,
percentuais, arquivos e exclusões em `tasks.md`; não usar testes de integração/E2E
ou a cobertura da base Ninja para cumprir a meta desta feature.

Integração: transação/constraints de confirmação, múltiplos cuidadores, UTC/local,
revisões de agenda, geração da janela, Django sessão/CSRF/acesso vencido e ausência
de duplicação em `Medication`. Testar SQLite e PostgreSQL no conjunto da 002/004.
Regressões: formulário/DRF legado, dashboard, relatórios, timeline e base Ninja.

Validação manual/E2E: tratamento em ambiente de teste, ver mês/semana/dia/agenda,
confirmar agora e registrar administração passada, conferir horário real no
histórico, trocar fuso, retomar foco e testar teclado/celular. Não é necessário
novo transporte push para concluir a apresentação, mas o fluxo completo de
tratamento mantém os critérios de push da 002.

## Riscos e pendências

- A 002 ainda é planejamento: não apresentar o calendário como utilizável antes
  da entrega dos contratos de agenda e confirmação.
- Validar escolha da biblioteca e licença durante a implementação.
- Confirmar limites de consulta, volume máximo e atualização em segundo plano.
- Testar a informação de horário real atravessando dias e fusos diferentes.
- Não implementar mudança de frequência clínica a partir de atraso registrado.


## Atualização: frontend Nuxt

A migração 009 deve projetar Medicações para Hoje, Calendário, Tratamentos e
Histórico, com componentes Vue reutilizáveis e contratos Ninja. Essa direção
substitui as propostas de templates Django/Bootstrap acima. Registro avulso é
preservado como ação secundária; não será a única tela de medicação. O usuário
autorizou iniciar a evolução da medicação durante a migração em 29/11/2026.

## Calendar event integration

Acrescentar `CalendarEvent` para compromissos próprios: criança, título, início,
término opcional, fuso IANA, local, notas, cancelamento, criador, datas de auditoria
e versão de edição. Migration aditiva, sem converter registros antigos. Constraint
para término posterior ao início; validações de campos/fuso no caso de uso.

Regras independentes de HTTP/ORM em domínio; casos de uso coordenam autorização,
validação e escrita transacional. Usar versão para rejeitar edição concorrente
com 409. Django ORM persiste eventos; routers Ninja tipados sob `/api/v2/calendar-events/`
expõem listagem/criação, detalhe/edição e cancelamento com sessão/CSRF. Endpoints
legados permanecem intactos. Permissões próprias e acesso não vencido são exigidos.

A projeção conjunta do calendário combina três origens com IDs discriminados:
`dose:<id>`, `administration:<id>` e `event:<id>`. Cada origem mantém seus próprios
casos de uso e permissões. A consulta de eventos considera interseção de intervalos
com a janela e trata início sem término como ponto. Aplicar filtros e paginação
sem ocultar resultados; nunca expor doses por possuir somente permissão de eventos.

Reutilizar navegação de período, cartões, detalhe e campos de data/hora no Nuxt;
separar formulário de compromisso e confirmação de dose. Fontes de dados são
adaptadas a uma união tipada de apresentação. Cancelar evento não chama serviço
que encerra tratamentos. Não implementar drag-and-drop sem definição específica.

Testar unidades de validação, interseção, filtros, discriminação, autorização e
concorrência com fronteiras mockadas, além de integração ORM/constraints/CSRF e
interface desktop/móvel claro/escuro. Exigir >=95% de linhas de todo código novo
Python/TypeScript; registrar comandos via uv run e evidências quando implementado.


## Implementação incremental de Upcoming care

Aplicativo Django aditivo `careplans` guarda CalendarEvent e MedicationTreatment.
O catálogo compartilhado fornece os formulários e CRUD autenticado Ninja em
`/api/v2/workspace/resources/events/` e `treatments/`. Exige permissões próprias
de cada ação e leitura de criança. Não modifica endpoints DRF nem tabelas antigas.

`careplans.queries.upcoming` aplica janela de 72 horas, autorização e filtros;
reutiliza o gerador puro de horários de `core.medications.domain.schedule`.
Leitura de doses também exige core.view_medication. Cancelamentos são filtrados.
Erros de agenda/fuso retornam validação traduzida, sem inventar horários.
`GET /api/v2/upcoming/` possui schema Ninja tipado e sessão Django.
`UpcomingCare.vue` reutiliza AsyncState, useResource, useAutoRefresh e ActivityIcon;
CareOverview integra o componente sem acoplar renderização às regras de agenda.
Migrações novas são aditivas; implantação somente em babybuddy-test após backup.


## Calendar and dose confirmation — implementação

careplans.queries reutiliza a projeção autorizada para montar 42 dias no fuso
Django ativo; GET /api/v2/calendar/ aceita ano/mês/criança. GET /upcoming/ mantém
eventos em 72h e limita doses ao dia local; dose_days=3 serve à página Medicações.
Confirmados são projetados a partir de Medication, independentemente da revisão
atual ou encerramento do tratamento.

DoseAdministration é uma tabela aditiva com ocorrência prevista única por
tratamento/horário, chave UUID única, vínculo protegido com Medication, ator e
instante de gravação. confirm_dose é transacional, bloqueia tratamento, valida
permissões, assinatura da prescrição, pertencimento à agenda e horário efetivo,
cria Medication e vínculo juntos. A assinatura normaliza quantidade; mudanças
de criança, dose, instruções ou agenda invalidam a projeção antiga. Retentativa
com mesma chave/ator/modo/horário retorna o registro original. Conflitos retornam
409; validação retorna 422. POST /treatments/{id}/confirm/ usa Ninja, sessão e CSRF.

Nuxt: CalendarWorkspace coordena a consulta; CalendarMonthGrid renderiza dias;
AgendaEntry e DoseConfirmation são reutilizados nas três superfícies. Datas,
permissões e estado vêm do backend. Mutation mantém UUID durante retry, não
confirma offline; polling pausa durante o formulário. MedicationWorkspace separa
agenda e histórico sem novo cadastro avulso. ChildSelector e ChildIdentity
compartilham foto/nome/nascimento e usam controles nativos de disclosure/botões,
Escape, clique externo e foco de retorno. Estilos usam tokens semânticos.

SQLite valida integração local; a garantia transacional e constraints é exercitada
com ORM, enquanto testes unitários isolam fronteiras. Não afirmar teste concorrente
em PostgreSQL: essa plataforma não foi executada nesta rodada.
