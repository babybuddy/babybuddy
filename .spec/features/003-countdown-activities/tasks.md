# 003 — Tarefas

Referências: [especificação](spec.md) e [plano técnico](plan.md).

## Planejamento

- [x] Confirmar planejamento sem implementação nesta etapa.
- [x] Confirmar cadastros reutilizáveis, contagem, conclusão com histórico e notas.
- [x] Confirmar Web Push sem página aberta.
- [x] Conferir cronômetros existentes, integração Django/Ninja e plano de medicação.
- [x] Separar decisões confirmadas de propostas e pendências operacionais.
- [x] Especificar snapshots, permissões, concorrência, recuperação e validação.
- [x] Registrar responsabilidades, direção de dependências e contratos propostos.
- [x] Validar documentos, links locais e consistência do índice.

## Implementação futura

- [ ] Validar propostas de limites, cancelamento e destinatários das notificações.
- [ ] Implementar regras puras e testes de duração, snapshots e transições.
- [ ] Adicionar presets/execuções e migrations aditivas, com constraints e índices.
- [ ] Implementar gerenciamento de preset e início idempotente por criança.
- [ ] Implementar conclusão, cancelamento e notas com controle de concorrência.
- [ ] Implementar inscrições, preferências e fila push compartilhada.
- [ ] Implementar worker, leases, retries, expiração e observabilidade.
- [ ] Expor API Ninja tipada com sessão, CSRF, permissões e contratos documentados.
- [ ] Implementar cartões reutilizáveis, contagem, histórico, dashboard e timeline.
- [ ] Implementar service worker, consentimento, aviso e abertura da sessão.
- [ ] Localizar interface em pt-BR e verificar acessibilidade/celular.
- [ ] Testar cada comportamento executável, inclusive scripts, comandos e JS.
- [ ] Ampliar cobertura unitária e alcançar 95% de Python e JS separadamente.
- [ ] Rodar integrações SQLite/PostgreSQL e regressões do código existente.
- [ ] Reconstruir e conferir estáticos com comandos compatíveis com uv.
- [ ] Documentar uso, backup, configuração, worker e reversão operacional.

## Implantação futura

- [ ] Confirmar dispositivos e infraestrutura da VM.
- [ ] Preparar HTTPS, VAPID persistente, supervisor e variáveis Django/banco.
- [ ] Validar migrations em cópia de banco e definir janela de implantação.
- [ ] Verificar push real com todas as páginas fechadas e sessão expirada.
- [ ] Validar recuperação após reinício e descarte de notificações antigas.
- [ ] Confirmar histórico, notas e preservação dos cronômetros legados.

## Evidências desta etapa

| Verificação | Resultado |
| --- | --- |
| Leitura de `.spec/README.md`, base e template | Realizada |
| Inspeção de Timer, UI, permissões, timeline e API Ninja | Realizada, somente leitura |
| Consulta de documentação MDN e WebKit sobre push | Realizada em 2026-11-29; links no plano |
| Revisão documental e links locais | 18 documentos Markdown e 117 links locais validados; sem links ausentes, espaços finais ou blocos de código desbalanceados |
| Consistência de escopo e estado | Índice e projeto apontam para 003; critérios de implementação permanecem pendentes |
| `git diff --check` | Passou; arquivos novos também conferidos pelo validador documental |
| Código funcional, migrations e deploy | Não realizados; fora do escopo autorizado |
| Testes unitários, integração e cobertura | Não executados; etapa exclusivamente documental |

Validação documental executada em 2026-11-29 com `uv run --no-project python -`
(script temporário via stdin): percorreu `.spec/**/*.md`, verificou existência dos
destinos de links relativos, newline final, espaços finais, pares de fences,
presença dos três documentos da feature, título/estado e referências do índice.
Em seguida, `git diff --check`. Nenhum script de produção foi acrescentado.

### Cobertura exigida para a implementação

Ainda não há código novo de produção nem percentual a declarar. Na implementação,
preencher antes de marcar a feature concluída:

- Inventário do Python/JS de produção novo e das linhas alteradas em módulos legados.
- Suítes unitárias e mocks/fakes nas fronteiras de relógio, persistência e rede.
- Comandos exatos via `uv run`, incluindo o escopo de arquivos não executados.
- Resultado e percentual mínimo de 95% por linguagem, separados de integração/E2E.
- Resultado das integrações, regressões e verificação real de push em dispositivo.

## Encerramento

- [ ] Concluir e validar a implementação com todas as evidências acima.
- [ ] Registrar limitações e resultado efetivamente entregue em `spec.md`.
- [ ] Atualizar índice e estado para concluída somente após os critérios de aceite.

O planejamento pode estar concluído enquanto a feature permanece **especificada**.
Não interpretar as tarefas de planejamento marcadas como funcionalidades disponíveis.
