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
