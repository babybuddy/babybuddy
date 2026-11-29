# Countdown Activities — Tasks

Estado: implementada em `babybuddy-test`; aceite de push real no Android pendente.
Validação em 2026-11-29. Referências: [spec](spec.md), [plan](plan.md).

## Implementação entregue

- [x] Regras puras de duração, snapshots, prazo e transições.
- [x] Presets reutilizáveis; editar/arquivar sem alterar execuções anteriores.
- [x] Execuções por criança, início idempotente, conclusão e cancelamento atômicos.
- [x] Histórico paginado, filtros e notas posteriores com controle de versão.
- [x] Migrations aditivas, constraints e permissões readonly/caregiver/admin.
- [x] API Ninja com sessão, CSRF e autorização explícita.
- [x] Componentes Nuxt reutilizáveis, relógio sincronizado e polling sem interromper edição.
- [x] Visão geral e histórico da nova interface; cronômetro clássico preservado.
- [x] Inscrições Web Push, fila, leases, retries, TTL e revogação por sessão/acesso.
- [x] Service worker sem cache autenticado; consentimento explícito por dispositivo.
- [x] Traduções gettext/pt-BR, ícones semânticos, temas e layout móvel.
- [x] Worker k3s com VAPID persistente em Secret; dependências completas na imagem.
- [x] Documentação de uso, configuração, backup e reversão.
- [x] Commit local; sem publicação Git ou alteração da produção.

## Evidências automatizadas

### Unitários Python

Escopo integral em `.coveragerc.unit`: `countdowns`, `notifications`, `api_v2`,
`dashboard.workspace` e demais módulos existentes listados na configuração,
incluindo `babybuddy.settings.base`. Migrations são verificadas por integração;
testes não compõem o denominador. Não foram excluídos módulos executáveis novos.
Mocks de ORM, relógio, provedor push e rede nos testes unitários.

```sh
uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.unit manage.py test countdowns.tests.test_unit countdowns.tests.test_api_unit notifications.tests.test_unit api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit careplans.tests.test_unit careplans.tests.test_calendar_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
```

Resultado: **89 testes passaram; 1.647/1.648 linhas, 99,94%**. Todos os módulos
alterados atingem 95%; notifications.services tem 100/101 linhas (99,01%).
Log local: `data/k3s-test/countdown-unit.log`.

### Unitários frontend

`frontend/vitest.config.ts` mede componentes/composables/libs e o novo service
worker, incluindo arquivos não executados. Integração de tela legada usa stub do
novo componente; a suíte própria testa a implementação real separadamente.

```sh
docker --context jatoba-docker build -f deploy/k3s/Dockerfile --target frontend-check -t babybuddy-frontend-check:countdowns .
# O target executa:
uv run --no-project npm run test:coverage
uv run --no-project npm run typecheck
```

Resultado: **79 testes, 10 arquivos; 99,28% de linhas**. Cada módulo executável
novo/alterado atinge pelo menos 95%; o menor novo é CountdownPresetEditor (95%).
Clock, push e service worker atingem 100%. Typecheck e geração Nuxt passaram.
Log: `data/k3s-test/countdown-frontend.log`. Configurações/reexports sem linhas
executáveis aparecem com zero no relatório; não são apresentados como código coberto.

### Integração e regressão (separadas da cobertura)

```sh
uv run --no-project --with-requirements requirements.txt python manage.py test countdowns notifications careplans api_v2 --settings=babybuddy.settings.test --verbosity=0
```

**113 testes passaram** em SQLite, incluindo constraints, rotas, autorização,
outbox única e logout impedindo envio. Log: `data/k3s-test/countdown-regression.log`.

PostgreSQL 17 descartável no Docker remoto: migrations passaram; quatro inícios
concorrentes com mesmo UUID produziram uma execução; quatro finalizadores
produziram uma conclusão; notas persistiram. Container/rede de teste removidos.
Isso não representa execução de toda a suíte PostgreSQL nem validação de todas
as corridas possíveis. Log: `data/k3s-test/countdown-postgres.log`.

## Verificação no ambiente de testes

- [x] Backup anterior de SQLite e mídia em `data/k3s-test/countdown-backup/`.
- [x] Rollout de backend, frontend e countdown-worker; imagens fixadas por digest.
- [x] Comparação das linhas preexistentes de core/careplans e hashes de mídia sem
      alterações; evidência `data/k3s-test/countdown-preservation.json`.
- [x] Execução descartável de um minuto pela UI, aba fechada antes do prazo.
      Worker concluiu 1,868681 s depois do vencimento, gravando exatamente 60 s.
      Reabertura exibiu histórico; notas salvas sem alterar duração/horários.
- [x] Criança, preset e execução QA removidos; modelo real **Arroto / 20 minutos**
      mantido, sem iniciar uma execução para a criança real.
- [x] Comparação visual do cronômetro clássico; fluxo legado preservado.
- [x] Layout 390 × 844 claro/escuro e desktop; seleção da criança e consentimento
      legíveis. Captura: `data/k3s-test/countdown-final.jpg`.
- [x] Chave VAPID carregável na imagem; dispatch sem fila retorna zero.

## Aceite pendente e limites

- [ ] Receber push real no **Android com Chrome**, todas as páginas fechadas,
      e tocar para abrir a execução correta.
- [ ] Validar esse mesmo fluxo com sessão expirada no dispositivo real.
- [ ] Ensaio operacional de parada/reinício do worker durante uma execução.

A validação móvel acima é de viewport, não de aparelho Android físico. O endereço
loopback do teste não é acessível no celular; o ensaio real exige HTTPS acessível
ao aparelho. Não houve inscrição real nem entrega a provedor push neste teste.
Retry, TTL, revogação e recuperação são cobertos por testes determinísticos, sem
alegar entrega exatamente uma vez pelo provedor. O backend conclui sem navegador;
a entrega do push depende do dispositivo, permissões, rede e serviço push.

O histórico Nuxt mostra contagens em seção própria; a timeline Django antiga não
foi modificada. A infraestrutura compartilhada não envia lembretes de medicação
automaticamente nesta entrega. Não houve implantação em produção.

## LAN HTTP Start regression — 2026-11-29

Ao acessar `http://192.168.10.1:18766`, Chrome não oferece `crypto.randomUUID`.
O botão gerava o identificador fora do tratamento de erros e falhava antes do POST.
Substituído por UUID v4 com `crypto.getRandomValues`, disponível nesse contexto,
preservando a chave em retries. A geração agora fica dentro de `useMutation`,
para exibir erro e liberar o botão se falhar.

Teste reproduziu a falha anterior (`crypto.randomUUID is not a function`). Após
correção, 80 testes passaram; cobertura frontend 99,28%, helper countdowns.ts
100%, CountdownWorkspace acima de 95%; typecheck e geração Nuxt passaram.
Comando: `docker --context jatoba-docker build -f deploy/k3s/Dockerfile --target frontend-check -t babybuddy-frontend-check:http-start .`, usando `uv run` dentro da imagem.
Logs locais: `data/k3s-test/countdown-http-before.log` e `countdown-http-check.log`.
A correção permite iniciar por HTTP; notificações push continuam exigindo HTTPS.
Rollout concluído em `babybuddy-test`; HTTP 200 pelo gateway LAN e bundle servido
contém o gerador corrigido. Não houve novo registro de atividade para validar a
publicação, nem alteração de dados do usuário.
