# Release Deploy Webhook

Estado: implementada; execução de publicação pendente. Data: 2026-11-30.

Publicar imagens de release com versão e latest. Após o job image concluir com
sucesso, usar o ambiente GitHub prod e seu secret EASYPANEL_DEPLOY_WEBHOOK para
acionar Easypanel por HTTPS. Nunca gravar o token no repositório ou nos logs.
Usuário confirmou que o serviço está configurado com ghcr.io/jairomr/babybuddy:latest.
A resposta do webhook indica aceitação do pedido, não conclusão da implantação.
Não alterar Dockerfile, volumes, bancos ou contratos de runtime.
Fonte: https://easypanel.io/docs/services/app

Falhas devem exibir o status HTTP ou uma categoria segura de transporte (DNS,
timeout, TLS, certificado, conexão recusada/resetada ou rede genérica), sem URL,
corpo da resposta, cabeçalhos ou mensagem bruta da exceção.
