# 006 — Plano técnico

Referências: [especificação](spec.md), [tarefas](tasks.md).

## Solução

Dois containers no mesmo pod: frontend estático Nginx (3000 e 8001) e Gunicorn
(8000), com um worker e duas threads. Nginx encaminha API e interface clássica
para Django; mídia é lida do PVC. Nuxt generate executa somente no build remoto.
O port-forward expõe apenas loopback no PC; CPU, banco e serviços ficam no Jatobá.

Configuração k3s_test herda o isolamento de sandbox, desliga DEBUG, exige chave
própria por Secret e serve os estáticos versionados via WhiteNoise. Nenhum modelo,
regra de negócio, endpoint ou contrato do frontend é alterado. Responsabilidade de
infraestrutura fica em deploy/k3s e settings, sem dependências novas no domínio.

PVC de 1Gi local-path exclusivo para SQLite e mídia, uma réplica, Recreate.
Inicializar o PVC com backup online SQLite antes de aplicar o Deployment.
Pod temporário de transferência não executa a aplicação e é removido após uso.
Init container executa migrations; atualizações posteriores preservam o PVC.
Secret de registry é reutilizado no novo namespace; chave Django gerada para testes.

## Validação

Unitário de settings com ambiente mockado: segredo ausente/curto, DEBUG desligado,
SQLite/mídia fixos apesar de DATABASE_URL e hosts de loopback. Cobertura em
.coveragerc.unit incluindo o módulo novo; demais unitários de 005 como regressão.
Dockerfiles/Nginx/YAML declarativos validados por build remoto, nginx -t, dry-run
server-side, probes, login, leitura autenticada e restart com conferência dos dados.

## Limites

Volume local ao único nó: não oferece alta disponibilidade nem backup externo.
Backup local permanece disponível; não excluir PVC/namespace ao atualizar.
O túnel precisa ser reaberto se o pod atendido for substituído. Dados são a cópia
de 29/11/2026, sem sincronização automática com produção.
