# 057 — Tasks

- [x] Confirmar escopo app/API e inspecionar contratos atuais.
- [x] Ler instruções e template; documentar plano e critérios.
- [x] Concluir recibos e integração de todas as operações contempladas.
- [x] Concluir revisões e horários explícitos.
- [x] Unitários isolados e cobertura >=95% dos módulos novos/linhas alteradas.
- [x] Integração SQLite/PostgreSQL, falha após commit e concorrência.
- [x] Contrato HTTP com aplicativo e dados sintéticos.
- [x] Registrar artefatos e limitações, sem confundir testes com implantação.

Destino remoto compartilhado da execução, com subdiretório próprio backend:
/home/jairomr/builds/babybuddy-for-android/offline-care.Xn7OXb/backend.
Imagem disponível: babybuddy-pumping-test:20261205. Validar digest no relatório.
Resultados registrados abaixo.

## Resultados em Docker no Jatobá — 05/12/2026

- Suíte API/countdowns/estoque: 292 testes, todos os executados aprovados; o único
  skip exige PostgreSQL e foi executado separadamente nesse banco.
- PostgreSQL 18 descartável: 8 integrações aprovadas, incluindo duas conexões
  concorrentes com a mesma chave e uma única mutação/recibo.
- 80 testes unitários isolados, sem misturar cobertura de integração. Os três
  módulos centrais novos têm 130 linhas executáveis, 100% cobertas. Nas linhas
  executáveis alteradas dos módulos medidos: 201/209 (96,17%). JSON preservado
  nos artefatos da execução, com linhas não cobertas identificáveis.
- `uv run --no-sync python manage.py makemigrations --check --dry-run`:
  sem alterações de modelo pendentes.
- Dois contratos HTTP Flutter/API aprovados: recuperação após resposta perdida,
  reabertura local, horários exatos, timer consumido, dose pendente/confirmada,
  contagem cancelada no horário original e nota com arquivo durável.
- Arquivos novos de notas são removidos se a transação/recibo falhar. Remoções
  já existentes continuam usando os callbacks de commit da aplicação.
- Revisão de estoque exclui horário de consulta/previsão; protege configurações
  e correções absolutas com o mesmo lock de criança usado pelos serviços atuais.

Imagem: `babybuddy-pumping-test:20261205`, digest
`sha256:050eddadb2cb0d91b4dd96c4398fb52a4e74fa9819dae6e3b066c54e85a449a7`.
Execução via `uv run --no-sync`, venv de teste somente leitura, 4 CPU/6 GiB.
Nenhum banco da família, publicação ou implantação foi usado.

## Requisitos da implantação

Aplicar a migração 0061 junto dos fontes desta feature antes de habilitar o
cliente offline. A sessão anuncia `offline_sync_version=1`; clientes antigos
podem ignorar os campos adicionais. Não remover recibos enquanto houver clientes
com operações pendentes: eles garantem reenvio sem duplicação.

Os testes não substituem instalação/uso no Android físico. Não há dispositivo
ADB disponível no Jatobá nesta execução. Essa validação permanece pendente.

## Publicação autorizada — 05/12/2026

- Usuário solicitou “Bora subir a nova api e app”.
- Fontes publicados em master e tag v3.4.0, commit
  9b99e6333e884acf4fc41226e5bc536ec61e5b58.
- Antes da tag, lint completo e cobertura/regressão no Docker Jatobá:
  1187 testes, cinco skips, mais um teste isolado aprovado. O teste de inventário
  de webhooks foi corrigido para excluir recibos internos de sincronização.
- Comando: `UV_NO_SYNC=1 DJANGO_TEST_PROCESSES=4 uv run --no-sync node node_modules/gulp/bin/gulp.js lint`,
  seguido do mesmo comando com `coverage`. Diretório exclusivo
  /home/jairomr/builds/babybuddy-for-android/offline-release.qw2sV6,
  imagem babybuddy-expression-lint:20261205, 4 CPU/6 GiB.
- Logs em artifacts/offline-care/api-release-check-final.log no checkout Android.
- CI 47546022519 aprovado em Python 3.11/3.12/3.13/3.14, incluindo os jobs finais.
- Container Release 47546219094: imagem e deploy aprovados.
- Imagem ghcr.io/jairomr/babybuddy:3.4.0, digest
  sha256:98492bb87c4cd1bf9de537898f42f6bd6fbed304327679cba40e854c93cca5f8.
- Servidor https://babybuddy.gcl.app.br/ verificado em 05/12/2026 às 17:14 UTC:
  health ok, sessão autenticada com user_id e offline_sync_version=1,
  capacidades version=1 e consulta de UUID inexistente com found=false.
  Essa consulta acessa a tabela de recibos criada pela migração 0061.
  Nenhum cuidado foi criado em produção para essa verificação.
- Evidência: artifacts/offline-care/api-live-verification.json no checkout Android.
