# 007 — Tarefas

Referências: [spec](spec.md), [plano](plan.md).

## Revisão visual e tradução — pendente

- [x] Preservar a referência fornecida e descrever a composição esperada.
- [x] Registrar localização integral no AGENTS.md e nas specs de gráficos e menus.
- [ ] Adequar diária/semanal à referência com componentes compartilhados.
- [ ] Definir paleta e ordenação por metadados sem inventar tipos ou registros.
- [ ] Auditar e corrigir strings, unidades, plurais e locales fixos do frontend.
- [ ] Validar pt-BR e inglês, cobertura >=95% e regressões temporais.
- [ ] Rever todas as telas/estados nos temas disponíveis e em desktop/celular.
- [ ] Registrar novas evidências antes de considerar a revisão concluída.

Nesta revisão, somente documentação e cópia da imagem de referência. Links e
estrutura documental validados; código, dados e deploy não foram alterados.
Os resultados abaixo são históricos da entrega inicial. Não comprovam aceite
da nova referência nem suporte visual integral aos temas: o usuário identificou
textos sem suporte consistente na versão inicial.

## Entrega inicial

- [x] Definir contrato, componentes e regras temporais.
- [x] Implementar projeção/API com metadados e cobertura unitária.
- [x] Implementar processamento puro, quatro gráficos e componentes compartilhados.
- [x] Integrar navegação, tema e ícone de fralda ao dashboard.
- [x] Validar unitários >=95%, integração, typecheck e build remoto.
- [x] Implantar no k3s preservando PVC; conferir dados e interface desktop/mobile.
- [x] Documentar contratos, resultados e limitações.


## Evidências em 29/11/2026

- 28 testes unitários Python passaram, isolando ORM, relógio e infraestrutura.
  Escopo completo de `.coveragerc.unit`: 316/316 linhas, 100%.
  Novos módulos `dashboard.activity_charts` (44/44) e
  `api_v2.activity_charts` (21/21): 100% cada.
  Exclusões inspecionadas: somente duas linhas preexistentes de URLs de mídia
  em DEBUG, nenhuma exclusão adicionada.
- 32 testes unitários Vitest passaram; escopo inclui todos os TS/Vue de `app/`
  e `nuxt.config.ts`, inclusive arquivos não executados. 474/475 linhas, 99,78%.
  Cada novo componente, composable e módulo de processamento: 100%;
  `CareDashboard.vue` alterado: 155/156, 99,35%. Arquivos apenas de tipos/reexports
  não têm linhas executáveis. CSS não entra na cobertura de JavaScript.
- Integração separada: 8 testes de períodos/rotas passaram. Regressão ampliada
  `api_v2.tests`: 31 testes passaram. Nenhum desses resultados foi usado para
  aumentar a medição unitária.
- Testes cobrem permissões, autenticação, período inválido, criança inexistente,
  mais de 500 registros, timestamps/date-only, meia-noite, pontos, timers ativos,
  sobreposições inclusive do mesmo tipo, lacunas, DST de 23/25h, escala semanal
  por dia em mudança de relógio, respostas fora de ordem, erro/retry, temas,
  toque/clique/teclado e navegação.
- Build estático e typecheck passaram no Docker remoto do Jatobá. Traduções
  compiladas/validadas com msgfmt (avisos de cabeçalho preexistentes).
- Imagens publicadas no registry privado e fixadas por digest em
  `deploy/k3s/kustomization.yaml`; dry-run e rollout no namespace
  `babybuddy-test` passaram, pod 2/2 Ready.
- Backup online SQLite e cópia de mídia antes do deploy em
  `data/k3s-test/charts-backup/`. Todos os hashes e contagens das tabelas
  `core_*` e todos os hashes de mídia são iguais antes/depois. PVC preservado.
- Conferência no navegador com dados reais: quatro gráficos, troca de data,
  tooltip, ida/volta entre semanas, período vazio, temas claro/escuro/sistema.
  Layout de celular de 390px sem overflow horizontal da página; timelines
  têm rolagem horizontal interna. Console sem erros.
- Ícone de fralda confirmado no resumo, histórico e legendas (cinco instâncias).
- Medição pontual após deploy: backend 94Mi/5m CPU, frontend 13Mi/1m CPU.
- Nenhuma alteração na VM de produção; nenhuma migration, sincronização ou
  reimportação de dados realizada.

### Comandos

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with coverage coverage json --rcfile=.coveragerc.unit -o data/k3s-test/charts-unit-coverage.json
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests.test_activity_charts_integration api_v2.tests.test_routing --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2.tests --settings=babybuddy.settings.test --verbosity=0
docker --context jatoba-docker build --target frontend-check -f deploy/k3s/Dockerfile -t babybuddy-frontend-check:007 .
docker --context jatoba-docker build --target backend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/backend:20261129-007 .
docker --context jatoba-docker build --target frontend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/frontend:20261129-007 .
kubectl --context default apply --dry-run=server -k deploy/k3s
kubectl --context default apply -k deploy/k3s
kubectl --context default -n babybuddy-test rollout status deployment/babybuddy --timeout=60s
msgfmt --check locale/pt_BR/LC_MESSAGES/django.po -o /tmp/babybuddy-charts.mo
git diff --check
```

O target `frontend-check` executa `uv run --no-project npm run test:coverage` e
`uv run --no-project npm run typecheck`. Relatório copiado da imagem:
`data/k3s-test/charts-frontend-coverage.json`. Logs de build/test/push e captura
`data/k3s-test/activity-timelines.jpg` são artefatos locais ignorados pelo Git.
Credenciais temporárias de push foram removidas após a publicação.

## Limites e continuidade

O histórico geral mantém seu limite existente de 500 por tipo; os gráficos usam
o contrato completo por período. A cópia de dados não sincroniza a VM.
Timers atualizam a cada minuto. Os formulários legados ainda abrem Django;
a migração completa ao novo frontend segue como direção das próximas features,
reutilizando os componentes desta entrega.
