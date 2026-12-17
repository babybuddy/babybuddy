# 054 — App Updates

- Status: in progress
- Created: 2026-12-04

## Objective

Administradores enviam APK e novidades na plataforma, revisam rascunho e publicam.
Aplicativo autenticado consulta o mesmo servidor e baixa uma versão compatível.

## Requirements

- Upload privado de APK até 200 MiB, sem alterar limites de anexos de cuidados.
- Extrair pacote, versionCode/versionName, certificado e SHA256; rejeitar pacote
  diferente, arquivo inválido e versão repetida. Um assinante v2/v3 nesta etapa.
- API autenticada por sessão; publicação/envio/retirada somente staff, com CSRF.
- Seleção por maior versionCode publicado e certificado instalado. Sem downgrade.
- Publicação manual, atualização opcional; retirada bloqueia novos downloads.
- Metadados de certificado no servidor não equivalem à verificação criptográfica:
  o instalador Android verifica a assinatura integral antes de atualizar.
- Armazenamento fora de mídia pública e persistente sob o pai de MEDIA_ROOT.
- Web em inglês/pt-BR com tema compartilhado; backend sem Java/SDK no runtime.

## Acceptance

Testes unitários >=95%, integração de permissões/CSRF/arquivo/migração,
web e APK compilados no Docker Jatobá. Inspeção de telas conectadas e instalação
real registradas separadamente. Sem implantação automática na família.

## Bootstrap

A primeira versão Android com o atualizador precisa de instalação manual. Uma
atualização da API não altera APKs antigos. Publicar o backend é uma etapa
separada da implementação local; não foi autorizado substituir a instalação da
família como ambiente de validação.

## Signing key changes

Staff may publish a higher version code signed with a new key. Update discovery
must only offer releases signed by the installed certificate. Devices using
the previous key do not automatically migrate to the new key.
