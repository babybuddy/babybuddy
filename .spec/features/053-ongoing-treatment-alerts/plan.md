# 053 — Technical Plan

Manter `end` opcional e `cancelled` como contrato legado. Acrescentar `schedule_mode`
e `alerts_started_at` com migração aditiva e defaults preservando agendas antigas.
Centralizar origem efetiva de agenda no serviço compartilhado de calendário e
confirmação. Não sobrescrever o início histórico do tratamento ao reativar.

Modo manual usa serviço próprio de confirmação sem agenda, criando Medication
e DoseAdministration atomicamente. `unscheduled` preserva essa distinção mesmo
após editar o tratamento; o horário técnico de ordenação não aparece como horário
prescrito em relatórios. Usa chave UUID persistida no cliente para repetição segura.

Serviço de aplicação autorizado lista tratamentos e altera estado atomicamente,
com controle de assinatura. Router Ninja em `/api/v2/`, sem alterar DRF. Web usa
componente de gestão em Remédios e formulário existente; Android adiciona gestão
nativa e cria/edita com campos/validações do contrato do servidor. Sincronizar
alarmes locais após salvar e manter erros visíveis sem alegar cancelamento remoto.

Testes de domínio/serviços com clocks, ORM e API isolados; integração real de
formulário, calendário, confirmação e migração em suíte separada. Executar Python
e frontend via `uv run`; Flutter, análise e APK em Docker no Jatobá.
