# 003 — Countdown Activities

- Estado: implementada no ambiente de testes; aceite de push Android pendente.
- Criada em: 2026-11-29.
- Atualizada em: 2026-11-29.
- Prioridade: implementação autorizada pelo usuário.
- Escopo atual: implementação autorizada em 29/11/2026; frontend Nuxt e teste k3s.
- Base consultada: `master`, commit `1638cfb02e2681c5a0c2f24fdf8d20048fda995a`,
  com alterações locais preexistentes, incluindo a base Ninja.

Documentos relacionados: [plano técnico](plan.md) e [tarefas](tasks.md).

## Problema e objetivo

Cadastrar uma atividade reutilizável com motivo e duração, iniciar uma contagem
regressiva, receber aviso ao terminar e consultar o histórico com notas posteriores.
O usuário não deve precisar cadastrar “Arroto — 20 minutos” a cada utilização.

Exemplo: cadastrar **Arroto**, duração **20 minutos**. Selecionar a criança e tocar
em **Iniciar**. A tela mostra o tempo restante; ao atingir o término, o servidor
conclui a execução e solicita uma notificação push. O histórico registra a sessão
de 20 minutos, permitindo anotar “Arrotou após alguns minutos”. No próximo uso,
basta iniciar novamente o mesmo cadastro.

## Decisões confirmadas e propostas

Confirmado pelo usuário:

- Planejar primeiro, sem implementar nesta etapa.
- Cadastro reutilizável: motivo e duração não precisam ser redigitados a cada uso.
- Contagem regressiva visível no navegador.
- Aviso via Web Push, inclusive sem a página aberta.
- Registro da execução ao terminar e possibilidade de adicionar notas depois.

Propostas para a primeira implementação:

- Associar cada execução a uma criança; cadastros reutilizáveis pertencem à
  instância e podem ser usados para crianças diferentes.
- Usar minutos inteiros de 1 a 1.440 no cadastro; armazenar duração em segundos.
- Conclusão automática ao atingir o prazo; cancelamento explícito antes dele.
- Não incluir pausa, retomada, recorrência nem alteração do prazo de uma execução.
- Notificar o usuário que iniciou a execução, nos dispositivos que ele habilitou
  para essa categoria. Não notificar todos os cuidadores por padrão.

Essas propostas completam o fluxo, mas não representam escolhas adicionais já
confirmadas pelo usuário. Dispositivos e infraestrutura são pendências de implantação.

## Comportamento atual e fontes

O `core.Timer` existente conta tempo decorrido, permite reinício e é apagado ao
ser convertido em outro registro. Não tem duração-alvo, cadastro reutilizável,
histórico próprio de conclusão nem despacho Web Push.

Fontes consultadas:

- [Modelos](../../../core/models.py), classe `Timer`.
- [Formulários](../../../core/forms.py), classe `TimerForm`.
- [Views](../../../core/views.py) e [rotas](../../../core/urls.py).
- [Contagem atual](../../../core/static_src/js/timer.js).
- [Menu de temporizadores](../../../core/templates/core/timer_nav.html).
- [Linha do tempo](../../../core/timeline.py) e [permissões](../../../core/apps.py).
- [Composição Ninja](../../../api_v2/api.py).
- [Plano de tratamentos](../002-medication-treatment-tracking/plan.md), que prevê
  Web Push, mas ainda não entrega essa infraestrutura.

As observações acima são de código local. Nenhuma funcionalidade desta especificação
foi implantada ou validada no navegador.

## Escopo e requisitos

| ID | Comportamento esperado |
| --- | --- |
| RF-01 | Criar e editar um cadastro reutilizável com motivo obrigatório e duração positiva; arquivar sem apagar execuções. |
| RF-02 | Iniciar uma execução de um cadastro ativo para uma criança, sem redigitar motivo ou duração. |
| RF-03 | Copiar motivo e duração para a execução; editar ou arquivar o cadastro não modifica sessões em andamento ou históricas. |
| RF-04 | Exibir tempo restante, progresso, duração total e horário previsto de término. |
| RF-05 | Continuar corretamente após recarregar, trocar de tela, suspender ou fechar o navegador. |
| RF-06 | Concluir e persistir a execução automaticamente no servidor ao atingir o prazo, independentemente de receber a notificação. |
| RF-07 | Enviar Web Push de término aos dispositivos inscritos e autorizados do iniciador, com a página fechada. |
| RF-08 | Listar histórico por criança, período e situação, com motivo, duração, início, término e responsável. |
| RF-09 | Adicionar e editar notas de execuções finalizadas sem mudar motivo, duração ou horários históricos. |
| RF-10 | Cancelar antes do prazo, preservando a duração efetiva e identificando a sessão como cancelada; não enviar aviso de conclusão. |
| RF-11 | Evitar duplicação por duplo toque, repetição de requisição, múltiplas abas ou workers concorrentes. |
| RF-12 | Aplicar autenticação, permissões Django e expiração de acesso à interface, API e envio de push. |
| RF-13 | Integrar navegação, dashboard e linha do tempo existentes, com interface responsiva e traduções pt-BR. |

## Cadastro reutilizável e execução

O cadastro contém **motivo**, **duração padrão** e situação **ativo/arquivado**.
Motivo é texto livre de até 255 caracteres, removendo espaços nas extremidades;
texto vazio é inválido. A proposta não impõe unicidade de motivo: duas configurações
podem ter durações diferentes, exibidas junto do nome para distingui-las.

Cada toque confirmado em **Iniciar** cria uma execução nova. Repetições da mesma
requisição reutilizam a mesma chave de idempotência e retornam a execução existente.
Uma ação nova recebe outra chave; não deduplicar por motivo ou pelo horário.
Na tela de cadastros, mostrar sessões ativas para evitar iniciar outra por engano.
Permitir atividades simultâneas, inclusive para crianças diferentes.

O servidor define início e término previsto. Uma execução guarda uma cópia do
motivo e da duração, além do vínculo com o cadastro, criança e iniciador.
Arquivar impede novos inícios, mas deixa sessões atuais concluírem normalmente.
Reativar permite voltar a usar o cadastro. Não oferecer exclusão física pela nova UI.

Não criar `Timer`, `Medication`, `TummyTime` ou uma nota genérica como substituto
do registro desta execução. A nova atividade é seu próprio registro histórico.
Concluir o intervalo significa que o temporizador terminou; não afirma que o bebê
arrotou ou que algum resultado clínico ocorreu. Esse resultado pode ser descrito nas notas.

## Tempo, conclusão e cancelamento

- Estados persistidos: `running`, `completed`, `cancelled`.
- `due_at = started_at + duration_seconds`, comparando instantes em UTC.
- Restante: `max(0, due_at - server_now)`; arredondar segundos para cima na tela.
- Progresso: tempo decorrido dividido pela duração, limitado entre 0% e 100%.
- A atualização visual não decremente um contador como fonte de verdade: use o
  prazo e a referência de horário do servidor; resincronize ao retomar a página.
- Em conclusão normal, `ended_at = due_at`. Registrar separadamente quando o
  servidor processou a conclusão (`finalized_at`), sem alongar a sessão por atraso.
- Se o processo de fundo parar, reconciliar as sessões vencidas quando retornar.
  O histórico será recuperado com os horários originais, sem duplicação.
- Antes da persistência confirmada, a tela pode mostrar “Tempo encerrado —
  aguardando confirmação”, sem afirmar que houve gravação ou envio bem-sucedidos.
- Cancelamento antes de `due_at` grava `ended_at` no instante do servidor e duração
  efetiva inferior à prevista. Não conta como atividade concluída de 20 minutos.
- Se o pedido de cancelamento chegar em ou após `due_at`, concluir a execução e
  responder conflito com o estado atual. Um cancelamento repetido retorna o
  resultado já salvo; concluir nunca reabre uma sessão cancelada.
- Notas podem ser editadas em sessões concluídas ou canceladas, com autor da
  última edição, data e versão para detectar atualizações concorrentes.

## Interface proposta

Usar o menu **Temporizadores**, acrescentando **Contagens regressivas** e preservando
os cronômetros atuais. A seção nova tem três áreas:

1. **Atividades:** cartões reutilizáveis, como “Arroto · 20 min”, botão **Iniciar**,
   criança selecionada visível, criar/editar/arquivar conforme permissão.
2. **Em andamento:** cartões com motivo, criança, `19:59`, progresso, término
   previsto e opção de cancelar. No dashboard, mostrar as sessões ativas com link.
3. **Histórico:** sessões concluídas e canceladas, filtros, duração efetiva, acesso
   ao detalhe e **Adicionar notas**. Na linha do tempo, uma entrada por execução finalizada.

No detalhe, “Arroto — 20 minutos” permanece mesmo se o cadastro mudar depois.
Oferecer **Iniciar novamente** usando a configuração atual do cadastro; mostrar
essa duração antes de iniciar. Cadastro arquivado não oferece reinício.

Ativar notificações exige uma ação explícita. Mostrar estado por dispositivo:
ativo, negado, indisponível ou inscrição expirada. Falha de push não impede usar a
atividade nem consultar o histórico; não apresentar “notificações ativas” somente
porque a permissão foi concedida, sem uma inscrição salva com sucesso.

Usar texto e ícones além de cor, foco visível, teclado, campos com erros associados
e layout sem rolagem horizontal em celular. Anunciar conclusão uma vez com região
acessível; não ler cada segundo em leitores de tela. Estados offline devem indicar
que a contagem local continua, mas criação, cancelamento e notas precisam do servidor.
As strings de origem ficam em inglês, com localização no catálogo pt-BR.

## Notificações com a página fechada

O servidor agenda o envio; um service worker recebe Web Push e apresenta a
notificação, sem depender do JavaScript da página permanecer ativo. Exige HTTPS,
suporte do dispositivo e consentimento. Ver [Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API).
Em iPhone/iPad, prever o fluxo de instalação na tela inicial quando exigido pelo
ambiente, conforme [WebKit](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/).

“Navegador fechado” significa não depender de uma aba aberta. Não prometer entrega
com dispositivo desligado, aplicativo forçadamente interrompido, permissão revogada
ou restrições de segundo plano do sistema. A entrega no dispositivo não tem horário
exato garantido; distinguir conclusão, envio aceito pelo provedor e exibição.

Proposta: uma notificação de sistema por execução/dispositivo, sem repetição
periódica. A página aberta exibe o aviso visual, sem criar uma segunda notificação
de sistema por conta própria. Usar identificador estável para reduzir duplicações.
Texto genérico na tela bloqueada; ao tocar, abrir o detalhe com autenticação e notas.
Não incluir nome da criança ou observações no payload por padrão.

Vencimento proposto para envio: até 15 minutos após `due_at`, com tentativas
limitadas dentro da janela. Aviso atrasado informa que o prazo já terminou.
Após esse limite, manter o registro concluído e marcar a entrega como expirada.
Validar essa janela e a cadência do worker durante a implementação.

## Permissões propostas

Manter o alcance atual da instância; não introduzir isolamento por família nesta feature.

| Perfil | Cadastros reutilizáveis | Execuções |
| --- | --- | --- |
| Somente leitura | Consultar ativos | Consultar andamento e histórico |
| Cuidador | Consultar ativos | Iniciar, cancelar e editar notas conforme permissões concedidas |
| Administrador | Criar, editar, arquivar e reativar | Gerenciar e consultar |

Usar permissões distintas de visualizar/iniciar/alterar execuções e gerenciar
cadastros. Ter iniciado uma sessão não concede permissão para editar o cadastro.
Cada usuário gerencia apenas as próprias inscrições e preferências push.
Revogar acesso interrompe notificações, mas não apaga nem impede a conclusão de
atividades já iniciadas. Registrar iniciador e responsável pelo cancelamento.

## Critérios de aceite

- [ ] CA-01 (RF-01/02): cadastrar “Arroto — 20 minutos” uma vez e iniciar várias
      execuções independentes sem redigitar os campos.
- [ ] CA-02 (RF-03): editar para 15 minutos preserva sessões anteriores e atuais;
      arquivar bloqueia novos inícios sem afetar histórico ou conclusão em andamento.
- [ ] CA-03 (RF-04/05): restam 15 minutos após 5 minutos; recarregar, suspender,
      trocar dispositivo ou atravessar mudança de fuso não reinicia nem estende o prazo.
- [ ] CA-04 (RF-06): com todas as páginas fechadas, o servidor conclui e salva uma
      única sessão de 20 minutos, inclusive após recuperação de indisponibilidade.
- [ ] CA-05 (RF-07): dispositivo compatível e inscrito recebe push sem página aberta;
      clique abre a sessão correta, exigindo autenticação quando necessário.
- [ ] CA-06 (RF-08/09): histórico e linha do tempo mostram uma execução; adicionar
      notas depois preserva duração e horários; edição concorrente retorna conflito.
- [ ] CA-07 (RF-10/11): cancelamento e conclusão concorrentes têm resultado único;
      duplo toque e retries de início não criam sessões duplicadas.
- [ ] CA-08 (RF-07/12): negar notificações, desativar usuário, expirar acesso ou
      revogar inscrição impede envios indevidos e não apaga o histórico.
- [ ] CA-09 (RF-11): workers concorrentes e falhas de rede recuperam a fila sem
      duplicar registros; TTL vencido impede uma enxurrada de avisos antigos.
- [ ] CA-10 (RF-12/13): UI/API respeitam leitura/cuidador/admin, CSRF e acesso
      vencido; interface pt-BR funciona em celular e com teclado.
- [ ] CA-11: cronômetros, rotas DRF e registros anteriores continuam funcionando;
      adicionar a feature não converte nem apaga dados legados.
- [ ] CA-12: testes unitários de todo código novo/alterado, incluindo frontend,
      worker e scripts, atingem pelo menos 95% de linhas; integrações e regressões
      passam separadamente via `uv run`, com evidências em `tasks.md`.

## Fora do escopo inicial

Pausa/retomada, agendamento para começar depois, repetição automática, sequência de
etapas, prolongar prazo em andamento, relatórios estatísticos novos, exportação/importação
específica da feature, WhatsApp/SMS/e-mail, recomendações de duração e comprovação
automática de resultados. Não alterar as APIs DRF nem implementar tratamentos agora.

## Resultado desta etapa

Implementados presets reutilizáveis, execuções com snapshots e conclusão no servidor,
histórico com notas, API Ninja, componentes Nuxt e infraestrutura Web Push.
Implantados somente em `babybuddy-test`. Os critérios acima são o aceite integral,
ainda aberto: recebimento real de push no Android não foi verificado.
O histórico da nova interface apresenta as contagens em seção própria; a timeline
Django clássica permanece inalterada. Evidências e limitações em [tarefas](tasks.md).

## Implementação autorizada

Em 29/11/2026, usuário autorizou implementar e confirmou Android com Chrome
como alvo de push. Adotadas as propostas de 1–1440 minutos, cancelamento explícito,
notificação apenas ao iniciador e TTL de 15 minutos. UI nova em Nuxt; cronômetros
clássicos preservados. Apps countdowns e notifications isolam o novo domínio.
