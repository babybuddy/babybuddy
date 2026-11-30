# Container Release

Imagem: `ghcr.io/jairomr/babybuddy:1.0.6` (Linux amd64).
Runtime distroless Python/Debian 13 com **Nginx interno**, Gunicorn/Django e worker
de contagens. Sem shell, uv, Node/npm, pip, compilador ou gerenciador de pacotes.

## Fluxo HTTP

Proxy externo HTTPS → Nginx :8000 → Gunicorn 127.0.0.1:3000.
Nginx entrega Nuxt em `/app/frontend-dist` e estáticos em `/config/static`.
API, media e rotas clássicas são encaminhadas ao Django. Não há fallback global
SPA sobre erros da API. O APK usa a mesma API e não precisa contornar CSRF.

Nginx reconhece `X-Forwarded-Proto` apenas quando o peer TCP está em 10.0.0.0/8
(incluindo IPv4 mapeado em IPv6). O proxy externo deve sobrescrever esse cabeçalho.
X-Forwarded-For não define confiança. Origin, Referer e Host não são substituídos
por valores fixos. Gunicorn confia no Nginx local. A mesma origem HTTPS funciona
sem exigir CSRF_TRUSTED_ORIGINS adicional; outras origens requerem configuração.

## Persistência e atualização

| Item                                                   | Local                             |
| ------------------------------------------------------ | --------------------------------- |
| Código                                                 | `/app/www/public`                 |
| Volume                                                 | `/config`                         |
| Chave persistente                                      | `/config/.secretkey`              |
| SQLite existente                                       | `/config/data/db.sqlite3`         |
| Fotos                                                  | `/config/media`                   |
| Anexos privados de notas (feature 014, próxima imagem) | `/config/note-attachments`        |
| Estáticos                                              | `/config/static`                  |
| Sites Nginx                                            | `/config/nginx/site-confs/*.conf` |
| Configuração global versionada                         | `/app/nginx/nginx.conf`           |
| Porta pública                                          | `8000`                            |

Preservar o volume, SECRET_KEY explícita caso exista, PUID/PGID e configuração
PostgreSQL. Não criar banco vazio para substituir uma instalação existente.
Faça backup antes da atualização. A versão 1.0.4 não introduz migrations de dados.

O site padrão da LinuxServer 2.8.0 é reconhecido e migrado para a configuração
Nuxt/Django, com backup em `default.conf.pre-1.0.4`. O listener público usado é
8000, com TLS no proxy externo. Sites personalizados exigem adaptação explícita:
a inicialização falha com diagnóstico e preserva o original em vez de sobrescrevê-lo.
Arquivos antigos de configuração global, SSL e certificados permanecem no volume;
o arquivo global ativo é o versionado em `/app/nginx/nginx.conf`, sem depender
de usuários, módulos ou ferramentas da antiga distribuição Alpine.

PUID/PGID têm padrão 911. Bootstrap Python prepara permissões, valida `nginx -t`,
executa migrate/createcachetable/collectstatic e supervisiona os três processos.
Falha em um deles encerra os demais. Logs vão para stdout/stderr. A prontidão deve
ser verificada pela resposta da API através da porta 8000, não apenas pelo processo.

## Build e publicação

`deploy/release/Dockerfile` tem estágios separados para uv/Python, Nuxt e pacotes
Nginx/libpq de Debian compatível com o distroless. O runtime copia somente os
executáveis/bibliotecas necessários. Usa `uv sync --frozen` e compila psycopg2
contra libpq; não distribui psycopg2-binary. Dependências em pyproject.toml/uv.lock.

Executar builds e testes no Docker do Jatobá. A workflow `Container Release`
publica tags `vX.Y.Z` no GHCR usando token temporário do GitHub Actions. Após publicar as tags de versão e `latest`, o job `deploy` usa o ambiente
GitHub `prod` e o secret `EASYPANEL_DEPLOY_WEBHOOK` para solicitar implantação
por HTTPS. O serviço Easypanel deve usar `ghcr.io/jairomr/babybuddy:latest`.
O retorno do webhook confirma apenas a aceitação, não a saúde do serviço.

## Recuperação

Preservar uma cópia completa de /config e a versão anterior da imagem. Ao voltar
à imagem LinuxServer, restaurar também o `default.conf` compatível a partir do
backup; o arquivo novo encaminha Nuxt e não deve ser usado sem a imagem correspondente.
Nenhuma reversão deve substituir a chave ou converter/trocar o banco configurado.
A 1.0.3 sem Nginx é a versão com regressão de HTTPS; evitar usá-la como destino
permanente de recuperação. Registrar e validar a versão de retorno antes do deploy.

## Note Attachments (próxima imagem)

A feature 014 exige a migration `core.0042_note_attachments`. Não foi publicada
na imagem 1.0.6. Preserve o volume `/config` completo nos backups: anexos novos
ficam em `/config/note-attachments`, fora da mídia pública, e dependem dos registros
no banco para download autenticado. As imagens antigas de notas continuam em
`/config/media`. Fora do container, o diretório de anexos é irmão de `MEDIA_ROOT`.
O envio aceita até 20 arquivos por requisição, com 10 MB por arquivo e 90 MB decimais no total, incluindo a imagem legada
enviada junto. O navegador também reserva espaço para os campos multipart.
Esse orçamento fica abaixo dos 100 MB por requisição do Cloudflare Free/Pro;
um limite personalizado menor na zona ou em outro proxy ainda se aplica.
