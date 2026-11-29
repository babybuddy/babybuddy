# 003 — Plano técnico

Referência: [Countdown Activities](spec.md).

## Solução proposta

Evoluir o domínio `core` com dois conceitos: `CountdownPreset`, cadastro reutilizável,
e `CountdownActivity`, execução com histórico próprio. Não modificar o ciclo de vida
do `Timer` legado, cuja conversão apaga o objeto. Evitar criar uma sessão e um segundo
registro histórico: a execução é o registro canônico desde o início até a conclusão.

Organização proposta, a confirmar durante a implementação:

| Componente | Responsabilidade |
| --- | --- |
| `core/models.py` e migrations | Presets, execuções, constraints e índices |
| `core/countdowns/domain/` | Validação, cálculo de prazo/duração e transições puras |
| `core/countdowns/application/` | Cadastro, início, cancelamento, conclusão e notas |
| `core/countdowns/infrastructure/` | ORM e seleção de sessões vencidas |
| `api_v2/countdowns.py` e schemas | Routers Ninja tipados chamando casos de uso |
| Formulários, views e templates em `core` | Apresentação integrada ao Baby Buddy |
| `core/static_src/` | Contagem visual e interação, com testes unitários JS |
| App Django `notifications` | Inscrições, preferências e entregas Web Push reutilizáveis |
| Comandos de gestão | Concluir sessões e despachar fila independentemente de páginas |

Direção: apresentação → aplicação → regras de domínio; persistência e transporte
são dependências explícitas dos casos de uso. Regras puras recebem instantes e
valores, sem request, ORM ou relógio global. Usar ORM diretamente onde ele esclarece
a operação; interfaces apenas nas fronteiras necessárias a testes e isolamento.

O módulo de notificações é uma infraestrutura proposta, ainda inexistente. Deve
atender esta feature primeiro e permitir uso futuro por tratamentos, sem importar
regras de medicamento para contagens regressivas. A feature 003 não depende da
implementação da 002. Reconciliar contratos compartilhados quando a 002 for implementada.

## Dados e invariantes

`CountdownPreset`: motivo, duração padrão em segundos, ativo, autoria e datas de
criação/atualização. Interface aceita minutos inteiros; domínio valida 60 a 86.400
segundos em múltiplos de 60. Arquivar/reativar são alterações explícitas.

`CountdownActivity`: preset, criança, iniciador, cópia do motivo e da duração,
`started_at`, `due_at`, `status`, `ended_at`, `finalized_at`, cancelador opcional,
notas, autor/data da última edição, versão e chave de idempotência do início.

- Preset protegido contra exclusão enquanto houver sessões; sem delete público.
- Usuário removido pode deixar autoria nula, preservando o histórico. Definir a
  cascata da criança consistentemente com os registros `core` existentes.
- `duration_seconds > 0` e `due_at > started_at`; caso de uso garante soma exata.
- `running`: sem término/finalização/cancelador; `completed`: término igual a
  `due_at`; `cancelled`: `started_at <= ended_at < due_at`.
- `finalized_at >= ended_at` para estados terminais; enum e combinações protegidos
  por constraints. Não confiar só em `save()`, que não chama `full_clean()`.
- Índices por `(status, due_at)` para o worker e `(child, started_at)` para histórico.
- Unicidade de `(created_by, request_id)` para início idempotente. Payload divergente
  sob a mesma chave retorna 409. A chave pertence à ação, não ao preset.
- Versionamento otimista das notas e edições de presets impede sobrescrita silenciosa.

Adicionar migrations aditivas a partir das heads reais. O checkout apresenta
diferenças legadas de estado em idioma/fuso/opções de modelos: comparar com a base
antes de gerar migrations e não incluir alterações não relacionadas automaticamente.
Preservar todos os registros legados. Não aplicar migration de produção nesta etapa.

## Casos de uso e transações

1. **Gerenciar preset:** autorizar, validar, criar/editar ou arquivar/reativar.
2. **Iniciar:** autorizar, selecionar criança existente e preset ativo, copiar
   parâmetros e persistir a sessão atomicamente. Coordenar com edição/arquivamento
   concorrentes para que a cópia corresponda a uma versão consistente do cadastro.
3. **Concluir vencidas:** selecionar lotes limitados; transição condicional
   `running → completed` apenas com prazo atingido. Gravar sessão e evento de
   notificação na mesma transação. Retries retornam o resultado já existente.
4. **Cancelar:** serializar contra conclusão; usar relógio do servidor. Antes do
   prazo, cancelar; após o prazo, executar conclusão idempotente e informar conflito.
5. **Editar notas:** autorizar, exigir estado terminal e versão esperada; atualizar
   somente notas, autoria e versão. Não permitir editar snapshots históricos.
6. **Consultar:** queries paginadas, filtros validados, estado persistido e horário
   do servidor. GET não é o mecanismo responsável por concluir ou gerar notificações.

Usar `transaction.atomic()`, unicidade e atualização condicional; locks de linha
podem complementar no PostgreSQL, mas a correção não pode depender exclusivamente
de `select_for_update()` no SQLite. Tratar conflitos de unicidade com savepoint e
leitura do resultado existente. Rollback deve reverter também a criação do evento.

O worker conclui sessões mesmo quando o iniciador foi desativado ou perdeu acesso;
somente o envio depende do consentimento e autorização atuais. Erro no provedor
não desfaz a conclusão. Nunca manter transação aberta durante rede externa.

## Web Push compartilhado

Propor `PushSubscription`, preferências por usuário/dispositivo/categoria e
`NotificationDelivery`, com unicidade de evento/dispositivo. No primeiro corte,
a única categoria funcional é `countdown_completed`.

Uma inscrição pertence ao usuário autenticado. O cliente não escolhe o proprietário.
Tratar troca de conta no mesmo dispositivo sem reaproveitar silenciosamente a
inscrição da outra pessoa; revogar associação e registrar consentimento da conta
atual. Logout e gestão de dispositivos devem permitir desativar esse canal.

Selecionar biblioteca Web Push mantida durante a implementação; cadastrar dependências
com uv no fluxo de tooling então disponível, sem migrar o projeto inteiro por
conveniência. Chave privada VAPID vem de configuração segura e persistente; somente
a pública vai ao frontend. Nenhuma chave da migração de dados entra nos documentos.

Fluxo:

```mermaid
flowchart LR
    Preset[Cadastro: Arroto / 20 min] --> Start[Iniciar nova execução]
    Start --> Session[Execução persistida / prazo UTC]
    Session --> Screen[Contagem regressiva no navegador]
    Session --> Worker[Worker conclui no prazo]
    Worker --> History[Histórico e notas]
    Worker --> Queue[Entrega persistente]
    Queue --> Push[Provedor Web Push]
    Push --> SW[Service worker]
    SW --> Notice[Notificação / abrir execução]
```

Reivindicar entregas com lease e atualização condicional, recuperar leases expirados
após crash e processar lotes finitos. Revalidar acesso, inscrição, categoria e
estado antes do envio. Persistir tentativas, próximo envio e expiração. Respostas
404/410 desativam a inscrição; 429/5xx e timeouts admitem backoff limitado. Não
prometer exactly-once: um timeout após aceitação pode repetir o push. Usar `tag`
estável por execução para reduzir repetição visual no mesmo dispositivo.

Se não houver assinatura elegível na conclusão, registrar ausência de canal;
habilitar um dispositivo depois não dispara retrospectivamente todo o histórico.
Proposta: expirar aviso em `due_at + 15 minutos`, com TTL restante no provedor.
Após indisponibilidade maior, concluir normalmente, mas não despachar avisos expirados.

Validar endpoints push aceitos para impedir SSRF, recusar destinos internos e
redirecionamentos e limitar payload/chaves. Não registrar endpoints completos,
segredos, notas ou dados da criança nos logs. Texto genérico e URL relativa
validada da execução; clique usa somente destinos da própria aplicação.

Service worker deve ser servido no escopo da aplicação, respeitando `SUB_PATH`,
HTTPS e atualização controlada. `push` usa `showNotification()`; clique foca/abre
a tela correta, que exige autenticação e autorização. Preservar o manifest e não
armazenar respostas autenticadas em cache offline. Usar consentimento solicitado
por gesto explícito, com falhas e suporte detectados em tempo de execução.

Fontes consultadas em 2026-11-29:

- [MDN — Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API): mensagens via service worker sem página carregada.
- [MDN — Notifications API](https://developer.mozilla.org/en-US/docs/Web/API/Notifications_API/Using_the_Notifications_API): consentimento explícito, contexto seguro e notificações em dispositivos móveis.
- [WebKit — Web Push](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/): suporte de apps adicionados à tela inicial em iOS/iPadOS.

## API Ninja proposta

Rotas novas sob `/api/v2/`, namespace `api-v2`, compostas em `api_v2/api.py`:

| Método e caminho relativo | Finalidade |
| --- | --- |
| `GET/POST countdown-presets/` | Listar/cadastrar atividades reutilizáveis |
| `GET/PATCH countdown-presets/{id}/` | Consultar/editar/arquivar/reativar com versão |
| `GET/POST countdown-activities/` | Listar sessões ou iniciar por preset, criança e request ID |
| `GET countdown-activities/{id}/` | Estado, snapshots, notas, prazo e horário do servidor |
| `POST countdown-activities/{id}/cancel/` | Cancelar de forma idempotente |
| `PATCH countdown-activities/{id}/notes/` | Editar somente notas com versão esperada |
| `GET push/public-key/` | Consultar chave pública VAPID |
| `GET/POST push/subscriptions/` | Consultar/inscrever dispositivos próprios |
| `DELETE push/subscriptions/{id}/` | Revogar dispositivo próprio |
| `GET/PUT push/preferences/` | Consentimento da categoria nos dispositivos próprios |

Schemas separados para escrita/leitura; ISO 8601 com offset; status e versões
tipados; paginação limitada e erros 401/403/404/409/422 definidos. Autenticação
por sessão, CSRF e bloqueio de acesso expirado testados. Sem token DRF herdado nem
endpoint público de conclusão. A rota pública de service worker não expõe dados.

Compatibilizar os endpoints push com os propostos na feature 002. Não implementar
duas APIs de inscrição. Atualizar os testes de schema que hoje esperam só health,
mantendo a cobertura dos contratos legados em `/api/`.

## Integração Django e interface

- Permissões próprias para presets e execuções; ajustar `core/apps.py` para consulta
  de presets por cuidadores e somente leitura, sem conceder gestão do cadastro.
- Formulários/views chamam os mesmos casos de uso da API; templates usam tradução
  Django e catálogo pt-BR, com textos de origem em inglês.
- Adicionar sessão finalizada à linha do tempo uma única vez e cartão de andamento
  no dashboard. Preservar filtros de criança e verificações de permissões.
- Exibir contagem usando referência de `server_now` e relógio monotônico local,
  resincronizando ao voltar ao foco, após suspensão e periodicamente. `setInterval`
  serve só para renderização; não determina persistência ou push.
- Ao zerar, mostrar aviso visual e consultar confirmação do servidor. Coordenar
  com o service worker para não emitir segunda notificação de sistema na página.
- Admin não deve permitir alteração arbitrária de estados/horários: campos de
  controle ficam somente leitura e ações usam casos de uso. Registrar frontend,
  worker e scripts no escopo dos testes desde o início.
- Não adicionar webhook público ou exportação específica sem contrato próprio.
  Backups completos de banco devem incluir as novas tabelas.

## Execução e implantação planejadas

Propor um comando `process_countdown_activities` para conclusão e um dispatcher
compartilhado de push, executados continuamente ou periodicamente por supervisor.
Cadência inicial sugerida: 5 segundos, configurável; validar carga e atraso antes
de definir uma meta operacional. Registrar último ciclo, filas pendentes e falhas
sem dados pessoais. O processo precisa reiniciar automaticamente com o contêiner.

Desenvolvimento e testes do repositório usam `uv run`, conforme `AGENTS.md`. O
contêiner atual da VM não possui uv, como informado pelo usuário: sua documentação
operacional deve usar `python manage.py ...` no interpretador instalado, com as
mesmas configurações Django e banco do serviço. Não instalar uv na VM como requisito
implícito. Definir supervisor, volumes/chaves e comandos exatos ao inspecionar a
imagem realmente usada na implantação.

Implantar somente após backup, validação das migrations em PostgreSQL e preparo
de HTTPS, VAPID e worker. Reversão operacional desativa início/envios e para workers,
preservando tabelas/histórico; não apagar sessões para reverter a interface.

## Estratégia de validação

Unitários Python: relógio fixo, fake de persistência/fila e transporte mockado para
limites, snapshots, idempotência, permissões, transições, notas e retentativas.
Testar adaptadores ORM com managers/conexões mockados e modelos sem I/O; não contar
testes que usam banco como unitários. Cobrir o comando e falhas do worker.

Unitários JS: relógio, fetch, DOM, storage, APIs de notificação e service worker
substituídos por fakes, exercitando a lógica real. Incluir suspensão, clock skew,
reload, negação de permissão, falha de inscrição, click e deduplicação do aviso.

Ampliar `.coveragerc.unit` para todo Python de produção novo e medir linhas
modificadas dos módulos legados explicitamente. Criar escopo de cobertura JS com
todos os arquivos novos/alterados, inclusive não importados pelos testes. Exigir
95% em Python e JS separadamente, sem médias entre linguagens ou integração.
Inventariar exclusões; registrar arquivos, comandos, linhas e percentuais em `tasks.md`.

Separadamente: integração de ORM/constraints/rollback, corrida entre workers,
conclusão versus cancelamento e arquivamento versus início, SQLite e PostgreSQL;
rotas, CSRF, traduções, permissões e timeline/dashboard. Rodar regressões de
cronômetros, API DRF, base Ninja e acesso expirado. Reconstruir estáticos sem chamar
Gulp legado que invoque Pipenv silenciosamente; verificar os artefatos usados.

Validação real: iniciar atividade, fechar todas as páginas e verificar push no
dispositivo alvo; testar retomada, clique, reautenticação e notas. Não declarar
entrega operacional concluída com base apenas em mocks ou aceitação pelo provedor.

## Riscos e pendências

- Confirmar limites de duração, cancelamento e política de notificações propostas.
- Definir navegadores/dispositivos, instalação iOS e suporte a segundo plano.
- Preparar execução persistente do worker na imagem da VM, VAPID e observabilidade.
- Validar TTL de 15 minutos, cadência de 5 segundos e recuperação de indisponibilidade.
- Biblioteca push e comandos exatos de cobertura JS serão selecionados na implementação.
- Resolver diferenças legadas de migrations sem misturá-las à entrega desta feature.

## Implementação Nuxt e k3s — 29/11/2026

A autorização de implementação substitui a fase apenas documental. A lógica foi
isolada nos apps countdowns (presets, sessões, domínio, serviços e consultas) e
notifications (dispositivos, outbox e transporte). O Timer legado permanece intacto.
As telas são Nuxt; não foram duplicadas em templates Django. A seção Timers mantém
os cronômetros e acrescenta contagens reutilizáveis. Visão geral mostra andamento;
Histórico de atividades inclui a seção de contagens e filtros por período/situação.

APIs efetivas: GET /countdowns/, POST /countdowns/start/, GET /countdowns/{pk}/,
POST /countdowns/{pk}/cancel/ e /notes/; POST /countdown-presets/ e /{pk}/.
Atualizações usam POST para compartilhar o transporte CSRF existente do Nuxt.
GET /push/, POST /push/subscriptions/ e /push/subscriptions/{pk}/disable/ gerenciam
apenas dispositivos da conta autenticada. A única categoria é countdown_completed;
ativar/revogar dispositivo é seu consentimento, sem preferências redundantes.

O worker process_countdowns executa lotes de 100 a cada cinco segundos; recupera
vencidas sem depender de GET. Conclusão e criação da outbox são transacionais;
atualização condicional de status evita dupla finalização. Leases de 60 segundos,
cinco tentativas, backoff limitado e TTL de 15 minutos limitam envios atrasados.
404/410 revogam inscrição; permissões, expiração do usuário e sessão de login
vigente são revalidadas no despacho. Logout invalida o canal dessa sessão; após
novo login, o usuário pode ativar novamente no mesmo dispositivo.

Web Push usa pywebpush 2.5.0, dependências resolvidas com uv pip compile e fixadas
em requirements.txt, pois a imagem usa uv pip sync (não resolve transitivas).
Chaves VAPID persistem no Secret django do namespace de teste e nunca no Git.
Endpoints aceitos são HTTPS em FCM, Mozilla e Apple; sem redirecionamentos, timeout
10s e payload sem nome da criança/notas. Service worker no escopo da aplicação,
sem cache de respostas autenticadas, abre uma rota relativa autenticada.

O alvo confirmado é Android com Chrome. A implantação desta rodada é restrita
à cópia de testes no k3s, acessível pelo túnel local. Recebimento real no Android
continua dependendo de dispositivo inscrito e endereço HTTPS acessível por ele;
não confundir conclusão do servidor com aceitação pelo provedor ou exibição.
