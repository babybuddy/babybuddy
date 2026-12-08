# 053 — Ongoing Treatment Alerts

Status: implemented locally; visual verification pending. Created: 2026-12-04.

## Confirmed requirements

Implementação solicitada para tratamentos sem data final, com ativação/desativação.
Em 04/12 o usuário confirmou: **ativo repete alertas no intervalo cadastrado;
inativo interrompe alertas**, preservando cadastro e histórico. Inclui indicação
de uso se necessário, por exemplo a condição registrada pelo cuidador nas instruções.
O intervalo é fornecido pelo usuário, nunca definido pelo sistema a partir do nome
do medicamento. O exemplo de seis horas não constitui recomendação médica.

O usuário acrescentou tratamentos sem horário, intervalo ou prazo, apenas para
marcar que foram administrados. Três modos explícitos: `scheduled`, `when_needed`
e `manual`. O modo manual não gera alertas nem ocorrências pendentes e oferece
Dei agora/Já dei, mantendo idempotência e horário real no mesmo histórico.

O servidor já aceita `end=null`; o app não oferece gestão de tratamentos no fluxo
de Remédios. `cancelled` atualmente encerra geração de ocorrências; Android obtém
as doses via `/upcoming/` e agenda alarmes locais, removidos na sincronização.
Fontes: careplans/{models,forms,queries,administrations}.py, api_v2/upcoming.py,
MedicationWorkspace.vue, Flutter care_screen.dart e reminder_service.dart.

## Behavior

- Tratamento pode ficar sem data final, claramente identificado como contínuo.
- Ativar/desativar tem ação direta na web e no app, conforme permissão de alteração.
- Desativar não apaga registros nem confirma doses. Reativar abre novo ciclo no
  horário da ativação, sem reproduzir alertas do período inativo; datas e doses
  históricas são preservadas. Intervalo não é recalculado após confirmar dose.
- Uso se necessário usa intervalo e identifica lembretes como opcionais; ausência
  de confirmação não é tratada como dose obrigatória atrasada.
- Ao chegar o próximo lembrete se necessário, o anterior não confirmado deixa de
  aparecer como pendência. Doses efetivamente registradas continuam no histórico.
- Android sincroniza cancelamento dos alarmes após alteração confirmada. Mudanças
  de outro dispositivo dependem de sincronização/conectividade; não prometer
  cancelamento instantâneo em aparelho desconectado ou entrega sem permissão.
- Manter confirmação existente, idempotência, horários reais, autenticação e CSRF.

## Evidence and limits

Regra de produto para registrar instruções fornecidas, sem calcular prescrição,
quantidade, concentração, temperatura indicadora ou adequação clínica. Nenhuma
fórmula clínica/OMS é aplicada. Aritmética de agenda: origem + n × intervalo em
minutos, em UTC; limite final exclusivo e geração limitada à janela existente.
Na reativação, origem = máximo entre início cadastrado e horário da ativação.

Referência para a distinção conceitual de uso se necessário: CQC, “When required
medicines in adult social care”, atualização de 02/09/2025,
https://www.cqc.org.uk/guidance-regulation/adult-social-care/medicines-information-adult-social-care-services/when-required-medicines-adult-social-care .
Fonte verificada; população adulta em cuidados sociais, portanto não é referência
de dose pediátrica. Condição e intervalo dependem das instruções individuais.
Não inferir que vencer o intervalo significa que se deve administrar uma dose.

## Acceptance

- [x] Criar tratamento sem fim e conservar dados ao desativar/reativar.
- [x] Ativo gera alertas no intervalo; inativo não gera; reativação não repõe atrasados.
- [x] Históricos confirmados permanecem após alterações de estado.
- [x] Modo manual aceita ausência de início, fim e intervalo; não gera alertas,
      salva administrações explicitamente e não duplica ao repetir uma requisição.
- [x] Lembretes se necessário não são rotulados como doses obrigatórias atrasadas.
- [x] Permissões, assinatura obsoleta, datas, limites e compatibilidade têm testes.
- [x] Cobertura unitária >=95% do código novo/alterado, integrações separadas.
- [ ] Verificação visual web/app e limitações registradas em tasks.md.
