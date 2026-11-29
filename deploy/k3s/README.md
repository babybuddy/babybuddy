# K3s Test Environment

Ambiente de testes da cópia SQLite no k3s do Jatobá. Frontend estático Nuxt/Nginx,
Django/Gunicorn e banco executam no servidor; o PC mantém apenas um port-forward.
Nenhuma leitura ou escrita na VM de produção é necessária para operar este ambiente.

## Acesso

- Dashboard: http://127.0.0.1:3000/
- Interface clássica: http://127.0.0.1:8001/
- Conta: `local`, copiada do sandbox local. A chave de sessão é própria do cluster;
  sessões antigas podem exigir novo login.

O túnel foi instalado como serviço de usuário, com reconexão automática. Não foi
habilitado para iniciar automaticamente no login do computador:

```bash
systemctl --user start babybuddy-test-tunnel.service
systemctl --user status babybuddy-test-tunnel.service
systemctl --user stop babybuddy-test-tunnel.service
```

Para instalar o túnel em outra sessão deste checkout:

```bash
mkdir -p ~/.config/systemd/user
cp deploy/k3s/babybuddy-test-tunnel.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user start babybuddy-test-tunnel.service
```

O unit usa `/usr/local/bin/kubectl`, contexto `default` e `~/.kube/config`.
Como alternativa, sem serviço (não executar os dois simultaneamente):

```bash
kubectl --context default -n babybuddy-test port-forward --address 127.0.0.1 service/babybuddy 3000:3000 8001:8001
```

Para definir outra senha **somente no ambiente de testes**:

```bash
kubectl --context default -n babybuddy-test exec -it deployment/babybuddy -c backend -- uv run --no-project python manage.py changepassword local
```

## Componentes e isolamento

- Namespace `babybuddy-test`, sem Ingress, NodePort ou LoadBalancer.
- Deployment `babybuddy`: uma réplica, estratégia Recreate, containers sem root.
- Frontend Nginx serve o Nuxt pré-compilado; não há Node ou servidor Nuxt em execução.
- Backend Gunicorn: um worker, duas threads. Settings `babybuddy.settings.k3s_test`.
- PVC `babybuddy-data`: 1Gi, local-path, RWO; SQLite e mídia em `/app/data/local-sandbox/`.
- Requests da aplicação: 60m de CPU e 152Mi de memória. Limites: 1,2 CPU e 448Mi.
- Túnel: limite de 128Mi de memória e 10% de CPU no PC.
- Secret `django`: chave exclusiva. Secret `registry`: credencial do registry existente.
- O frontend acessa Django no mesmo pod; nunca acessa a VM nem recebe seu token.

O volume é local ao nó: persistência entre pods não equivale a backup ou alta
disponibilidade. Não excluir namespace/PVC durante atualizações.

## Atualizações

Executar os builds no Docker remoto, a partir da raiz. Trocar a tag por uma versão
nova; não sobrescrever tags já implantadas. As tags abaixo identificam esta entrega:

```bash
docker --context jatoba-docker build --target backend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/backend:20261129-009-parity3 .
docker --context jatoba-docker build --target frontend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/frontend:20261129-009-parity5 .
```

Publicar no registry com autenticação configurada no cliente Docker. Nesta entrega,
a credencial já usada pelo cluster foi utilizada por configuração temporária e
removida do PC após o push. Não colocar credenciais no Git ou nos argumentos.

```bash
docker --context jatoba-docker push 192.168.10.1:5000/babybuddy-test/backend:20261129-009-parity3
docker --context jatoba-docker push 192.168.10.1:5000/babybuddy-test/frontend:20261129-009-parity5
```

Atualizar os digests em `kustomization.yaml` com os retornados pelo push. O nome
`localhost:5000` corresponde ao registry já configurado no nó do k3s; o endpoint
`192.168.10.1:5000` é utilizado pelo cliente de build. Não mudar a configuração do
cluster para aplicar os manifests.

```bash
kubectl --context default apply --dry-run=server -k deploy/k3s
kubectl --context default apply -k deploy/k3s
kubectl --context default -n babybuddy-test rollout status deployment/babybuddy --timeout=60s
kubectl --context default -n babybuddy-test logs deployment/babybuddy -c backend --tail=30
kubectl --context default -n babybuddy-test top pods --containers
```

O init container executa migrations antes do backend. Nesta entrega não houve
migrations pendentes; persiste o aviso já existente de divergências de modelos
em `babybuddy`/`core`. Não foram criadas migrations automaticamente.

## Cópia inicial e recuperação

Arquivos locais, ignorados pelo Git, em `data/k3s-test/`:

- `seed/babybuddy.sqlite3`: backup consistente obtido pela API SQLite online.
- `seed/media/`: foto e mídia da cópia local.
- `inventory.json`: contagens e SHA-256 do conteúdo de cada tabela core e arquivo.
- `verification-seeded.json`, `verification-running.json`, `verification-restarted.json`:
  conferências antes da aplicação, durante execução e após trocar o pod.
- `http-check.json`: validação de login, 1 perfil, 74 atividades e hash da foto via HTTP.

Os originais em `data/local-sandbox/` permanecem intactos. O snapshot é pontual,
sem sincronização com produção. `.dockerignore` exclui dados, credenciais e caches
locais das imagens; a transferência inicial foi feita separadamente por kubectl.

`seed-pod.yaml` é um pod temporário para transferência. **Não faz parte do apply
normal**. Para restaurar outra cópia, parar a aplicação e preservar um backup do
volume existente antes de qualquer substituição. Preferir um PVC novo. Somente
com um destino vazio:

```bash
kubectl --context default -n babybuddy-test scale deployment/babybuddy --replicas=0
kubectl --context default -n babybuddy-test wait --for=delete pod -l app=babybuddy --timeout=60s
kubectl --context default apply -f deploy/k3s/seed-pod.yaml
kubectl --context default -n babybuddy-test wait --for=condition=Ready pod/babybuddy-seed --timeout=60s
kubectl --context default -n babybuddy-test exec babybuddy-seed -- test ! -e /app/data/local-sandbox/babybuddy.sqlite3
```

Continuar apenas se a última verificação confirmar que não existe banco no destino.
Não copiar sobre um SQLite em uso ou substituir dados existentes para atualizar código.

```bash
kubectl --context default -n babybuddy-test cp data/k3s-test/seed/. babybuddy-seed:/app/data/local-sandbox
kubectl --context default -n babybuddy-test delete pod babybuddy-seed --wait=true
kubectl --context default apply -k deploy/k3s
```

Conferir contagens/conteúdos e hashes antes de usar a cópia. Backups após novos testes
devem usar a API de backup online SQLite, ou parar o pod antes de copiar o arquivo.

Referências: [feature e validações](../../.spec/features/006-k3s-test-environment/tasks.md),
[port-forward do Kubernetes](https://kubernetes.io/docs/tasks/access-application-cluster/port-forward-access-application-cluster/),
[registry do k3s](https://docs.k3s.io/installation/private-registry).

## Countdown worker and Web Push

O deployment de testes inclui countdown-worker, executando:

```bash
uv run --no-project python manage.py process_countdowns
```

Para um ciclo administrativo controlado, use `--once`. O worker compartilha o
SQLite persistente, finaliza prazos a cada cinco segundos e despacha a outbox.
As tabelas countdowns_* e notifications_* fazem parte do backup completo do banco.
Não reverta apagando essas tabelas; interrompa o worker e o início de novas sessões
se precisar reverter operacionalmente.

Configure WEB_PUSH_PRIVATE_KEY (DER PKCS8 em base64url), WEB_PUSH_PUBLIC_KEY
(ponto P-256 não comprimido em base64url) e WEB_PUSH_SUBJECT (URL ou mailto de
contato) no Secret django, nunca em arquivos versionados. Preserve essas chaves
entre rollouts para manter inscrições válidas. Para Android fora do computador,
use uma publicação HTTPS autorizada; o túnel 127.0.0.1 é somente local.
