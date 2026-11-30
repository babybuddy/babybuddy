# 014 — Note Attachments

Estado: implementada localmente; implantação pendente. Criada em 2026-11-30.

Permitir vários arquivos e fotos por nota na nova interface. Preservar o campo
image e os arquivos existentes. Fotos reconhecidas mostram prévia; outros arquivos
oferecem download. Adicionar/remover anexos junto ao salvamento da nota.
Permissões seguem a nota: visualizar para download, adicionar/editar para gravar.
ALLOW_UPLOADS continua respeitado. Limite inicial de 25 MiB por arquivo e 20 arquivos
por envio, com mensagem traduzida. Anexos novos ficam fora da mídia pública.
Não alterar Nginx, banco configurado nem contratos da API legada.
