# 002 — Tarefas

Referências: [especificação](spec.md) e [plano](plan.md).

## Planejamento desta etapa

- [x] Confirmar que a etapa é apenas especificação e planejamento.
- [x] Confirmar Web Push com página fechada como canal de lembretes.
- [x] Mapear cadastro, histórico, API, dashboard e relatórios de medicação existentes.
- [x] Definir proposta de evolução que reutiliza `core.Medication`.
- [x] Registrar requisitos, regras, API proposta, critérios de aceite e estratégia de testes.
- [x] Identificar traduções pt-BR pendentes e o acesso atual pelo menu Atividades.
- [x] Detalhar confirmação com horário previsto, administrado e registrado separados.
- [x] Integrar requisitos e responsabilidades da feature Medication Calendar.
- [ ] Confirmar dispositivos alvo, infraestrutura de envio e definições operacionais antes da implantação.

## Implementação futura

- [ ] Preparar ambiente e dependências via uv, incluindo medições de cobertura Python/JavaScript.
- [ ] Implementar agenda, estados e progresso com testes unitários determinísticos.
- [ ] Criar modelos e migrations aditivas, preservando os registros existentes.
- [ ] Implementar tomada/não tomada, idempotência, concorrência e correções auditáveis.
- [ ] Implementar “Dei agora”/“Já dei antes”, relógio do servidor e retry com horário estável.
- [ ] Integrar edição/exclusão por formulário, DRF, admin e importação aos registros vinculados.
- [ ] Implementar permissões de tratamento, doses e inscrições push.
- [ ] Criar routers e schemas Ninja sob `/api/v2/` e atualizar testes de OpenAPI.
- [ ] Integrar Hoje/Calendário/Tratamentos/Histórico à navegação de medicação existente.
- [ ] Expor consulta limitada de ocorrências, snapshots e versões para a feature 004.
- [ ] Corrigir traduções, validar responsividade/acessibilidade e reconstruir assets.
- [ ] Implementar inscrição, revogação, service worker e tratamento de permissão negada.
- [ ] Implementar fila persistente, worker, leases, expiração e retries de Web Push.
- [ ] Validar cobertura unitária mínima de 95% e executar regressões separadamente via uv.
- [ ] Testar notificações com página fechada nos dispositivos alvo.
- [ ] Documentar e validar a operação do worker no ambiente de implantação.

## Matriz de validação prevista

| Critérios | Evidência esperada | Situação |
| --- | --- | --- |
| CA-01, CA-02 | Testes de cadastro, frequência, geração repetida, limites e fuso | Não executados |
| CA-03, CA-05, CA-06 | Relógio mockado: meia-noite, atraso, correção, fim e uso contínuo | Não executados |
| CA-04, CA-07 | Unitários de casos de uso + integração de transação, concorrência e histórico legado | Não executados |
| CA-08, CA-09 | Transporte mockado, worker/retries e teste real de página fechada | Não executados |
| CA-10 | Matriz de permissões, CSRF, sessão vencida e revogação antes do envio | Não executados |
| CA-11 | Testes JS, inspeção móvel/desktop, teclado e traduções | Não executados |
| CA-12 | Relatórios unitários com escopo explícito e execução separada das regressões | Não executados |
| CA-13, CA-14 | Agenda única, confirmação pelo calendário, três horários e idempotência de “agora” | Não executados |

## Evidência desta etapa

Somente documentação produzida. As leituras do código identificaram a funcionalidade
existente; não houve execução de nova funcionalidade de tratamento ou Web Push.
Validação documental da versão inicial executada com `uv run --no-project --no-config --offline python`:
links locais, espaços em branco e blocos de código conferidos em 15 documentos;
14 requisitos, 12 critérios de aceite e os três arquivos desta feature conferidos.
`git diff --check` também passou.

Revisão de 2026-11-29: adicionados RF-15/16 e CA-13/14, contrato dos horários de
administração e integração com a feature 004. Validação documental desta revisão:
21 documentos Markdown e 138 links locais validados, com 16 requisitos e 14
critérios de aceite conferidos nesta feature. Comando: `uv run --no-project python -`
(validador temporário via stdin para links, whitespace, fences, IDs e referências
do índice), seguido de `git diff --check`; ambos passaram. Os resultados de testes
funcionais continuam não executados.

Não reutilizar os 100% de cobertura da feature 001 como evidência desta feature.
A cobertura de tratamentos e lembretes só poderá ser informada após a implementação.

## Encerramento futuro

- [ ] Todos os critérios CA-01 a CA-14 atendidos com evidências.
- [ ] Cobertura unitária mínima comprovada, testes passando e limitações registradas.
- [ ] Documentação operacional e de uso atualizadas.
- [ ] Atualizar o índice e o estado para concluída somente após a entrega.

## Implementation update — 2026-11-29

Implementação iniciada mediante autorização do usuário. Entregue o gerador puro
de agenda em `core/medications/domain/schedule.py`: intervalos decorridos em UTC,
horários diários locais, limite final exclusivo, janela máxima de 62 dias,
validação de frequência e rejeição explícita de horários ambíguos/inexistentes.
Nenhum modelo, endpoint, tela ou serviço push foi implantado nesta etapa.
Persistência, confirmação auditada/idempotente, calendário Nuxt e push continuam
pendentes; esta base não representa um sistema de medicação utilizável.

Validação: 6 testes unitários sem banco/rede/relógio real, 70/70 linhas (100%)
incluindo todos os módulos de `core.medications`. Comandos:

```bash
uv run --no-project --with coverage coverage run --source=core.medications --data-file=data/.coverage.medication -m unittest core.tests.test_medication_schedule
uv run --no-project --with coverage coverage report --data-file=data/.coverage.medication --fail-under=95
```


### Upcoming care — incremento de persistência

Adicionados MedicationTreatment, formulário compartilhado e projeção de horários
futuros na Visão geral. A migração não converte administrações avulsas antigas.
Frequência exclusiva por intervalo em minutos ou horários diários; fuso IANA,
fim opcional e encerramento. Validação e evidências da entrega em
[004/tasks.md](../004-medication-calendar/tasks.md).
Continuam pendentes ocorrência persistente, confirmação com horário real,
auditoria, revisões, prévia e push; previsão não equivale a dose administrada.

### Interval units — 29/11/2026

- [x] Valor de intervalo e escolha Minutos/Horas com botões reutilizados.
- [x] Conversão no servidor, compatibilidade com interval_minutes e edição existente.
- [x] Validação de quantidade/unidade, frações de hora e exclusividade dos horários.
- [x] Catálogos pt-BR e testes de projeção traduzida.
- [x] Testes unitários: 63 testes; 981/981 linhas (100%) no escopo .coveragerc.unit.
- [x] Regressão de careplans + api_v2: 79 testes passaram.
- [x] Registrar resultado final da revisão visual e implantação.

Comandos:

    uv run --no-project --with-requirements requirements.txt --with coverage coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit careplans.tests.test_unit --settings=babybuddy.settings.test --verbosity=0
    uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
    uv run --no-project --with-requirements requirements.txt python manage.py test careplans api_v2 --settings=babybuddy.settings.test --verbosity=0
    docker --context jatoba-docker build --target backend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/backend:20261129-interval-units .

Todos os módulos novos/alterados de produção estão no escopo unitário, inclusive
careplans.forms com 100%. Não houve mudança de código executável Vue/TypeScript:
o formulário reutiliza os componentes existentes. Integração não compõe a medição
unitária. Logs ignorados em data/k3s-test/interval-unit.log e interval-regression.log.


Revisão no navegador: formulário anterior inspecionado; novo intervalo com 8 Horas
e 30 Minutos conferido, incluindo seleção exclusiva dos botões, tradução e campo
numérico. Desktop claro e celular 390x844 claro/escuro verificados. Rascunho de teste
descartado sem salvar tratamento; tema e viewport restaurados.
Rollout do backend 20261129-interval-units concluído no namespace babybuddy-test;
frontend existente reutilizado. Nenhuma migration ou alteração de dados necessária.
Manifesto fixado por digest. Produção e Git remoto não alterados.

### Optional treatment instructions — 29/11/2026

- [x] Modelo e formulário aceitam orientações vazias; projeção informa required=false.
- [x] Migration 0003 registra blank=True sem SQL de alteração de dados/coluna.
- [x] Testar criação sem campo, texto vazio e edição com orientações preenchidas.
- [x] Testar resumo sem orientações e sem separador sobrando.
- [x] 64 testes unitários; 981/981 linhas (100%) no escopo .coveragerc.unit.
- [x] 81 testes de careplans + api_v2 passaram; integração separada da cobertura.

Executados novamente os comandos de unidade/cobertura e integração registrados
em Interval units acima, com as mesmas suítes e o escopo completo. Modelos,
formulários e queries têm 100% cada. Logs em
data/k3s-test/optional-instructions-unit.log e optional-instructions-regression.log.
Sem mudança de código frontend: os componentes existentes consomem required=false.

    uv run --no-project --with-requirements requirements.txt python manage.py sqlmigrate careplans 0003 --settings=babybuddy.settings.test
    docker --context jatoba-docker build --target backend -f deploy/k3s/Dockerfile -t 192.168.10.1:5000/babybuddy-test/backend:20261129-optional-instructions .

sqlmigrate retornou no-op. Nenhum conteúdo existente é apagado pela migration.

Rollout concluído em babybuddy-test; migration 0003 aplicada com sucesso.
Validação no container implantado confirmou required=false na projeção do formulário
e aceitação de valor vazio. Sem escrita de tratamentos durante essa verificação.
Produção não alterada; imagem fixada por digest no manifesto de teste.


### Calendar confirmation — incremento

Implementados ocorrência confirmada persistente, vínculo com Medication,
horários previsto/real/registro, ator, retry por UUID, assinatura de agenda e
confirmação compartilhada entre calendário/Visão geral/Medicações. A interface
oferece Dei agora ou Já dei antes. Registro de dose não altera intervalos futuros.
Evidências e limites desta entrega em [004/tasks.md](../004-medication-calendar/tasks.md).
Push, Não dada, auditoria de correções e revisões completas seguem pendentes.
