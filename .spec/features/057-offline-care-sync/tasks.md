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

## Implantação ainda não realizada

Aplicar a migração 0061 junto dos fontes desta feature antes de habilitar o
cliente offline. A sessão anuncia `offline_sync_version=1`; clientes antigos
podem ignorar os campos adicionais. Não remover recibos enquanto houver clientes
com operações pendentes: eles garantem reenvio sem duplicação.

Os testes não substituem instalação/uso no Android físico. Não há dispositivo
ADB disponível no Jatobá nesta execução. Essa validação permanece pendente.
