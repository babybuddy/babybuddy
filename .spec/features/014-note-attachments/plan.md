# Note Attachments — Plan

Modelo core.NoteAttachment com FK para Note, arquivo privado, nome original,
tamanho e MIME verificado. Arquivos em diretório irmão de MEDIA_ROOT, preservado
por /config na imagem. Download Ninja autenticado com nosniff; somente imagens
reconhecidas podem ser exibidas inline. CRUD de notas recebe arquivos multipart e
IDs de remoção, validando propriedade antes de salvar. Limpeza de arquivos após
commit via sinal; em falhas de upload, remover arquivos criados parcialmente.

Componente Vue reutilizável recebe anexos existentes, arquivos pendentes e IDs
removidos, mantendo alterações até Salvar. Integração no RecordEditor para notas.
Unidades isolam ORM/storage; integração cobre persistência/permissões/download;
frontend cobre seleção, remoção, prévia, envio e validação.

O orçamento agregado é validado por `noteUploads.ts` antes do envio de FormData,
sem ler/copiar o conteúdo dos arquivos para memória; usa File.size, UTF-8 dos
campos e reserva de cabeçalhos multipart. A validação de domínio inclui anexos e
substituição da imagem legada. Nenhum contrato de Nginx ou Cloudflare é alterado.

Limite individual ajustado por solicitação do usuário para 10.000.000 bytes
(10 MB decimais), inclusive substituição da imagem legada. O editor bloqueia
arquivos vazios ou maiores antes de chamar a API; o backend repete a validação.
