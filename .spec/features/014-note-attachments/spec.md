# 014 — Note Attachments

Estado: implementada localmente; implantação pendente. Criada em 2026-11-30.

Permitir vários arquivos e fotos por nota na nova interface. Preservar o campo
image e os arquivos existentes. Fotos reconhecidas mostram prévia; outros arquivos
oferecem download. Adicionar/remover anexos junto ao salvamento da nota.
Permissões seguem a nota: visualizar para download, adicionar/editar para gravar.
ALLOW_UPLOADS continua respeitado. Limite inicial de 25 MiB por arquivo e 20 arquivos
por envio, com mensagem traduzida. Anexos novos ficam fora da mídia pública.
Não alterar Nginx, banco configurado nem contratos da API legada.

## Cloudflare upload budget

Cada envio de notas tem limite agregado de 90.000.000 bytes, abaixo dos 100 MB
por requisição dos planos Free/Pro do Cloudflare. O frontend verifica arquivos,
valores UTF-8 e reserva por parte multipart antes de transmitir; o backend
revalida a soma dos anexos e da imagem legada enviada junto. Mantidos 20 arquivos
e 25 MiB por arquivo. Excesso exibe erro traduzido e mantém a edição para que o
usuário remova arquivos e tente novamente. Não dividir o salvamento em gravações
parciais. A configuração real da zona não foi inspecionada: Cloudflare permite
um limite personalizado inferior, assim como outros proxies da implantação.
Fonte: https://developers.cloudflare.com/support/troubleshooting/http-status-codes/4xx-client-error/error-413/
