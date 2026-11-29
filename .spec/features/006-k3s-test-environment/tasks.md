# 006 — Tarefas

Referências: [especificação](spec.md), [plano](plan.md).

- [x] Conferir cluster, capacidade, storage, Docker remoto e registry existentes.
- [x] Definir isolamento, recursos e acesso por túnel.
- [x] Implementar imagens, Nginx, manifests e configuração Django isolada.
- [x] Validar testes unitários e cobertura >=95%.
- [x] Construir/publicar imagens no Jatobá.
- [x] Copiar SQLite/mídia para PVC exclusivo e conferir conteúdo.
- [x] Implantar, testar login/leitura e verificar persistência após restart.
- [x] Documentar comandos de operação e resultados.

## Evidências

Implantação concluída; nenhuma alteração na VM de produção.

## Resultado em 29/11/2026

- Deployment disponível, 1 réplica e 2/2 containers, namespace `babybuddy-test`.
- PVC `babybuddy-data`, 1Gi, Bound; estratégia Recreate.
- Build e execução no Jatobá, sem Node/Django locais.
- Imagens fixadas por digest em `deploy/k3s/kustomization.yaml`.
- Backup SQLite online e mídia transferidos separadamente das imagens.
- Conteúdo de todas as tabelas `core_*` e hashes de mídia iguais antes/depois
  da implantação e após substituir o pod. Originais locais preservados.
- Login HTTP com CSRF, leitura autenticada de 1 perfil e 74 atividades, foto com
  SHA-256 equivalente e estáticos clássicos HTTP 200.
- Túnel de usuário ativo e reconectado automaticamente após o restart do pod.
- Medição pontual: backend 88Mi/1m CPU, frontend 12Mi/1m CPU; túnel local ~16 MB.
- Credencial de registry temporária removida do PC após push; chave Django própria.

## Testes e cobertura

23 testes unitários passaram. Código novo medido: `babybuddy.settings.k3s_test`,
100% (10/10 instruções). Escopo ampliado de `.coveragerc.unit`: 249/249, 100%,
incluindo código não executado. Apenas testes unitários contam nessa medição.
Arquivo de evidência: `data/k3s-test/unit-coverage.json` (ignorado pelo Git).

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage report --rcfile=.coveragerc.unit
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage json --rcfile=.coveragerc.unit -o data/k3s-test/unit-coverage.json
uv run --no-project --with black black --check babybuddy/settings/k3s_test.py babybuddy/tests/test_k3s_settings_unit.py
```

Dockerfiles, Nginx, YAML e unit systemd são configuração declarativa: validação
por builds e execução reais, dry-run no servidor, nginx -t e systemd-analyze.
Essas integrações não entram na cobertura Python.

```bash
docker --context jatoba-docker build --target backend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/backend:20261129-2 .
docker --context jatoba-docker build --target frontend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/frontend:20261129-1 .
docker --context jatoba-docker run --rm --user 1000:1000 192.168.10.1:5000/babybuddy-test/frontend:20261129-1 nginx -t
kubectl --context default apply --dry-run=server -k deploy/k3s
kubectl --context default apply -k deploy/k3s
kubectl --context default -n babybuddy-test rollout status deployment/babybuddy --timeout=60s
kubectl --context default -n babybuddy-test rollout restart deployment/babybuddy
kubectl --context default -n babybuddy-test rollout status deployment/babybuddy --timeout=60s
systemd-analyze --user verify ~/.config/systemd/user/babybuddy-test-tunnel.service
kubectl --context default -n babybuddy-test top pods --containers
git diff --check
```

Smoke test da imagem backend como UID 1000 executou `uv run --no-project python
manage.py check`, com chave temporária injetada sem imprimir o valor. Passou após
ativar `UV_NO_CACHE=1`, corrigindo acesso ao cache de build criado como root.
Nginx -t, ambos os builds, dry-run, rollout, HTTP e restart passaram.
Validação documental: 29 documentos e 165 referências locais conferidos;
`git diff --check` sem erros.

## Limitações

Não foi alterada a VM de produção. A cópia não sincroniza novos registros da VM.
O volume local-path depende do nó único; não representa alta disponibilidade.
Aviso preexistente de divergências de modelos `babybuddy`/`core` permanece: migrations
executadas não tinham pendências e nenhuma migration foi gerada automaticamente.
Túnel instalado/iniciado, sem enable automático no login; pode ser iniciado pelo
comando documentado. Guia: [operação](../../../deploy/k3s/README.md).
