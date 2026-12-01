# 041 — Skip Medication Dose

Status: published as API 1.0.12; device validation pending. Autorizado em 01/12/2026, incluindo API.

Pular registra uma ocorrência como Não dada, sem criar Medication nem afirmar administração.
O card sai de Alertas apenas após resposta confirmada; permanece no calendário/Remédios.
Não altera o tratamento ou outras doses. Pular → Confirmar que não foi dada.
Permissões iguais à confirmação; CSRF/sessão, idempotência persistente, conflito
entre cuidadores e assinatura do tratamento preservados. API antiga não oferece botão.
Implantação do backend e teste no aparelho são evidências separadas.
