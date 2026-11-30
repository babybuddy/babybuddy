# Distroless Nginx Runtime

Estado: implementada, validada no Docker do Jatobá e publicada como 1.0.4; implantação pública pendente.

## Objetivo e limites

Restaurar Nginx interno mantendo a imagem distroless. O pedido de distroless não
inclui remover Nginx ou transferir a entrega do site para WhiteNoise/Gunicorn.
O usuário autorizou reconhecer HTTPS encaminhado por proxies 10.*.

Após o planejamento, o usuário solicitou a imagem corrigida para produção.
Validar antes de publicar; implantação pública depende do destino correto.
Não trocar banco nem modificar dados da instalação em uso nos testes.
O APK permanece cliente da mesma API, sem mudanças para contornar CSRF.

## Arquitetura alvo

```mermaid
flowchart LR
  C[Android / navegador] -->|HTTPS| P[Proxy externo]
  P -->|HTTP :8000 + Host e X-Forwarded-Proto| N[Nginx interno]
  N --> F[Frontend Nuxt compilado]
  N --> S[Estáticos em /config/static]
  N -->|HTTP 127.0.0.1:3000| G[Gunicorn / Django]
  G --> D[(Banco configurado)]
  G --> M[Uploads em /config/media]
  W[Worker de contagens] --> D
```

Nginx, Gunicorn/Django e worker pertencem à mesma imagem e contêiner, preservando
a operação atual. Um supervisor Python gerencia os três processos. A imagem
final contém seus executáveis e bibliotecas, sem shell, gerenciador de pacotes,
compiladores, Node/npm ou uv. Distroless não exclui o executável Nginx.

## Responsabilidades e rotas

| Requisição | Responsável | Comportamento |
| --- | --- | --- |
| `/` | Nginx | `index.html` do Nuxt compilado em `/app/frontend-dist` |
| `/_nuxt/*` | Nginx | Assets compilados; ausentes retornam 404, nunca HTML |
| Arquivos públicos do frontend | Nginx | Allowlist dos caminhos realmente gerados pelo build |
| `/static/*` | Nginx | Arquivos de `/config/static`, gerados por collectstatic |
| `/api/*` e `/api/v2/*` | Django | Proxy para Gunicorn; preservar método, corpo, cookies e códigos HTTP |
| `/media/*` | Django inicialmente | Preservar contenção de caminho, cache e comportamento atual; não criar alias que amplie acesso |
| Login, administração e demais rotas clássicas | Django | Fallback de rota para Gunicorn, não para index.html |

A interface atual usa rotas hash; o fragmento não chega ao servidor. Não instalar
fallback SPA global que converta erros da API ou rotas clássicas em HTML 200.
WhiteNoise deixa de ser responsável pelo frontend e pelos estáticos públicos.
Django continua sendo o proprietário das regras de acesso aos dados e uploads.

## HTTPS e proxies confiáveis

1. O proxy externo termina TLS e sobrescreve `X-Forwarded-Proto` com o protocolo
   original. Deve preservar o Host público. Não há domínio fixo na imagem.
2. Nginx avalia o endereço TCP imediato, antes de qualquer transformação real-IP.
   `10.0.0.0/8` é confiável; incluir a forma IPv4 mapeada em IPv6 nos testes.
   `X-Forwarded-For` nunca concede confiança a uma origem.
3. Para esse peer, aceitar `X-Forwarded-Proto: https` ou `http`. Cabeçalho ausente,
   inválido ou vindo de outro peer usa o protocolo recebido pelo próprio Nginx.
   Não confiar em um valor arbitrário enviado diretamente por um cliente.
4. Nginx sobrescreve o cabeçalho enviado ao Gunicorn com o resultado normalizado,
   preservando o Host público. Não reescrever Origin, Referer ou cookies.
5. Gunicorn escuta somente em `127.0.0.1:3000`, confia apenas no Nginx local e
   reconhece o protocolo encaminhado. Não publicar a porta 3000.
6. Django mantém CSRF, autenticação e ALLOWED_HOSTS. HTTPS na mesma origem deve
   funcionar sem exigir uma lista adicional em CSRF_TRUSTED_ORIGINS. Origens
   diferentes continuam precisando de autorização explícita.

Reconhecer um proxy confiável não autentica usuários nem libera origens CSRF
arbitrárias. Não usar `forwarded_allow_ips=*`, não confiar em todas as redes
privadas e não introduzir middleware WSGI para substituir Nginx.

## Persistência, configuração e compatibilidade

- Preservar `/config/data/db.sqlite3`, `/config/media`, `/config/.secretkey`,
  PUID/PGID, banco PostgreSQL configurado e `/app/www/public`.
- Preservar integralmente `/config/nginx`, certificados e arquivos existentes.
  Inventariar a configuração real antes da implementação. Não sobrescrever
  nem ignorar silenciosamente customizações do usuário.
- A configuração padrão de Nginx será versionada com a imagem. A inicialização
  preparará arquivos persistentes ausentes e verificará compatibilidade. Uma
  configuração antiga reconhecida poderá ter migração explícita com backup;
  configuração personalizada incompatível deve gerar diagnóstico e impedir
  uma inicialização parcialmente funcional.
- A porta pública obrigatória continua 8000. Inventariar usos anteriores de
  80/443 e TLS interno antes de converter configurações existentes; não remover
  listeners utilizados por uma instalação como efeito colateral.
- Nginx/Gunicorn/worker executam com o usuário configurado após a preparação
  das permissões. PID, cache e temporários do Nginx usam diretório gravável
  dedicado em `/config/nginx`, sem exigir escrita no filesystem da imagem.
- Testar upload de fotos, limite de corpo compatível com a instalação antiga,
  tempos de resposta e headers de cache. HTML e service worker não devem ficar
  presos no cache; assets com hash podem usar cache longo.

## Build e ciclo de vida

Build em múltiplos estágios no Docker do Jatobá: dependências Python por
`uv sync --frozen`, Nuxt no estágio Node e Nginx/bibliotecas ABI-compatíveis em
estágio Debian da mesma versão do distroless. Copiar somente binários,
bibliotecas, configuração e assets necessários para a imagem final; fixar
versões/digests e registrar a árvore de dependências do Nginx.

Bootstrap Python prepara permissões e chave sem substituí-la, preserva o banco,
executa migrations/cache/collectstatic conforme o contrato e valida `nginx -t`.
Inicia Gunicorn local, Nginx e o worker; a prontidão é verificada pela API. Uma falha
de qualquer processo encerra os demais e retorna erro. SIGTERM deve encerrar
Nginx, Gunicorn e worker ordenadamente, sem shell/supervisor externo.
Readiness verifica a aplicação através do Nginx; processo vivo isoladamente
não significa serviço pronto. Logs seguem stdout/stderr, sem credenciais.
