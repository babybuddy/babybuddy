# Care Event Stream

Status: implemented and validated; deployment pending. Autorizado em 02/12/2026 para atualizar widgets Android.
SSE autenticado em /api/v2/care-events/ informa apenas invalidação de leituras de
crianças, alimentação, fraldas e timers. Não publica notas, nomes ou credenciais.
API REST continua sendo fonte dos dados. Reconexão usa Last-Event-ID; sem replay:
qualquer revisão diferente exige reler os dados. Exclusões e alterações retroativas
precisam invalidar. Acesso e sessões vinculadas são revalidados durante a conexão.
