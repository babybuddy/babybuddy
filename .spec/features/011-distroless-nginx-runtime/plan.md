# Implementation Plan

1. **Inventário:** comparar a configuração persistida no volume com a imagem
   LinuxServer 2.8.0, identificar listeners, certificados, uploads, redirects e
   customizações. Registrar diferenças e não editar o volume original.
2. **Runtime:** incluir Nginx e a árvore de bibliotecas no distroless, manter
   bootstrap Python e adicionar supervisão/prontidão dos três processos.
3. **Roteamento:** Nginx entrega Nuxt/static e encaminha Django ao loopback;
   preservar as rotas clássicas e a proteção de media. Remover a responsabilidade
   de entrega do site de WhiteNoise somente nessa implementação validada.
4. **Protocolo:** interpretar HTTPS para peer TCP 10.0.0.0/8 no Nginx, normalizar
   os headers enviados ao Gunicorn, manter CSRF e autenticação.
5. **Compatibilidade:** validar migração numa cópia do volume existente e numa
   instalação PostgreSQL sintética. Preservar chave, fotos, registros e hashes
   de senha. Não escrever na instalação em uso pela família.
6. **Entrega:** imagem versionada, evidências, backup e procedimento de
   atualização/rollback. Identificar a implantação pública antes de aplicar.

## Evidência já coletada

Imagem antiga baixada e inspecionada no Docker do Jatobá:
`linuxserver/babybuddy:2.8.0`, digest
`sha256:81ffeb763cbcb9f8b9807abca05e5c46170bd2777a88f441ec35b79b3e6dc813`.
Seu Nginx encaminha para `127.0.0.1:3000`; Gunicorn confia em 127.0.0.1/::1.
A inicialização mantém chave/banco/media em /config. A imagem publicada 1.0.3
removeu Nginx e recebe diretamente do proxy externo. Esta decisão foi rejeitada
pelo usuário e foi corrigida pela feature 011, com validação no Docker do Jatobá.

O ensaio de correção WSGI não representa a arquitetura aceita. Seus arquivos
foram retirados dos fontes e arquivados fora do build, em
`babybuddy-for-android/artifacts/rejected-wsgi-proxy/`. Esse ensaio não foi publicado.
