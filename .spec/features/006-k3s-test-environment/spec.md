# 006 — K3s Test Environment

- Estado: concluída.
- Criada em: 2026-11-29.
- Prioridade: entrega atual.

Documentos: [plano](plan.md), [tarefas](tasks.md).

## Problema e objetivo

Executar o ambiente de testes da feature 005 no k3s do Jatobá para reduzir consumo
no computador do usuário. Preservar a VM de produção, a cópia SQLite local e mídia.

## Escopo e requisitos

- RF-01: build remoto no Docker do Jatobá; imagens sem dados pessoais ou credenciais.
- RF-02: namespace babybuddy-test, PVC próprio, uma réplica e estratégia Recreate.
- RF-03: copiar SQLite de forma consistente e conferir contagens e hash da mídia.
- RF-04: servir Nuxt pré-compilado em Nginx e Django em Gunicorn; sem dev servers.
- RF-05: acesso por port-forward em loopback, preservando URLs locais 3000/8001.
- RF-06: configurações isoladas, chave Django própria e recursos limitados.
- RF-07: reiniciar o pod sem perder dados; documentar atualização e recuperação.

## Critérios de aceite

- [x] Builds remotos, rollout e acesso HTTP funcionam.
- [x] Dados e foto conferidos no PVC e preservados após reinício.
- [x] Nenhuma alteração na VM de produção ou nos dados locais originais.
- [x] Configuração Python nova com testes unitários e cobertura >=95%.
- [x] Manifests validados no servidor e comandos/evidências documentados.

## Decisões

Cluster default em k3s.jatoba.gcl.app.br, nó jairo-jatoba, storage local-path.
Usar registry existente, com credencial já utilizada pelo cluster. Não criar
Ingress/NodePort: o acesso continua limitado ao túnel autenticado do kubectl.

## Resultado

Ambiente implantado no Jatobá, com dados conferidos após reinício e acesso por
túnel local com reconexão automática. Ver [operação](../../../deploy/k3s/README.md)
e [evidências](tasks.md).
