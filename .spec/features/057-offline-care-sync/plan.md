# 057 — Technical Plan

Modelo OfflineOperation em core, migração0061. Serviço em
dashboard/offline_operations coordena transação, exclusão concorrente por usuário,
fingerprint e persistência do recibo; adaptador Ninja em api_v2/offline recebe
cabeçalhos/argumentos e traduz erros. Endpoints existentes aderem explicitamente
por decorator, sem interceptar login/logout ou outras mutações administrativas.

Revisões calculadas da projeção editável e anexos; comparar sob transação antes
de editar/remover. Recursos com versões/assinaturas próprias mantêm suas regras.
Reenvio de multipart compara conteúdo dos arquivos, não boundary HTTP.

Validar em Docker no Jatobá, uv run, backend isolado. Medir unidade separada de
integração, cobrir erros e rollback e registrar comandos/percentuais nas tarefas.
Nenhuma publicação está autorizada nesta etapa.
