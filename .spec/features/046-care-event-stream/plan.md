# Care Event Stream — Technical Plan

Marcador UUID persistido por recurso, compartilhado entre processos/SQLite/Postgres.
Signals ORM após commit cobrem formulários e ambas APIs; rollback não invalida.
Sem fila de histórico: digest opaco inclui revisões permitidas e permissões atuais.
Ninja faz autenticação e transporte; core mantém invalidadores; REST mantém domínio.
Lease SSE 20s, heartbeat/consulta de marcador a cada 2s, duas conexões por processo
para preservar threads REST no runtime release (2 workers x 4 threads). Nginx
respeita X-Accel-Buffering:no. Nenhuma alteração de contrato de implantação.
Não suporta atualização feita por SQL/QuerySet.update fora dos caminhos ORM vigiados.
Migração aditiva 0057 não altera cuidados existentes. Testes unitários >=95%,
integração SQLite e HTTP real em Docker isolado Jatobá. Não implantar sem pedido.
