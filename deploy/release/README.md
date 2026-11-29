# Container Release

Imagem de produção: `ghcr.io/jairomr/babybuddy:1.0.3` (Linux amd64).
O estágio final usa `gcr.io/distroless/python3-debian13`, fixado por digest no
Dockerfile. LinuxServer é referência de compatibilidade, não a imagem base.

O runtime contém Python, dependências da aplicação, bibliotecas nativas e frontend
compilado. Não contém shell, uv, Node, npm, pip, gerenciador de pacotes, compilador,
Nginx ou Supervisor. Ferramentas de construção ficam nos estágios de build. Dependências são definidas
em `pyproject.toml` e fixadas em `uv.lock`; o build usa `uv sync --frozen --no-dev`.
`psycopg2` é compilado a partir do código-fonte e usa a libpq do sistema;
`psycopg2-binary` não é utilizado.

| Contrato | Valor |
| --- | --- |
| Aplicativo | `/app/www/public` |
| Volume persistente | `/config` |
| Chave persistente | `/config/.secretkey` |
| SQLite existente | `/config/data/db.sqlite3` |
| Fotos/mídia | `/config/media` |
| Estáticos gerados | `/config/static` |
| Porta HTTP | `8000` |
| Usuário/grupo da aplicação | `PUID` / `PGID`, padrão `911` |
| Fuso horário | `TIME_ZONE`, ou `TZ`, ou `UTC` |
| Banco | SQLite existente ou PostgreSQL configurado |

## Inicialização

`SECRET_KEY` explícita tem precedência. Sem ela, reutiliza `/config/.secretkey`;
se o arquivo não existir, gera uma chave uma única vez, sem executar Django shell.
Arquivo vazio ou com múltiplas linhas causa falha explícita, sem substituir a chave.

O entrypoint seleciona `babybuddy.settings.container`, inclusive quando a instalação
antiga define `babybuddy.settings.base`. Prepara os diretórios e permissões de
`/config`, depois abandona os privilégios de root para os IDs configurados.
Migrations, cache e collectstatic executam como esse usuário. Falha na preparação
impede iniciar os serviços. O processo Python inicial gerencia Gunicorn e o worker
de timers; encerra ambos ao receber SIGTERM e falha se um serviço terminar.

Gunicorn/WhiteNoise serve o frontend Nuxt compilado e estáticos. Django atende API,
rotas existentes e mídia local, com verificação de contenção do caminho em
`/config/media`. Para notificações push, use HTTPS e chaves persistentes
`WEB_PUSH_PRIVATE_KEY`, `WEB_PUSH_PUBLIC_KEY` e `WEB_PUSH_SUBJECT`.

## Atualização de uma instalação existente

Faça backup do banco e do volume antes da atualização. Mantenha o mesmo volume
montado em `/config`, a chave e os IDs de usuário/grupo. O código permanece em
`/app/www/public`; não monte código antigo sobre esse diretório.

- SQLite: mantenha `/config/data/db.sqlite3`, sem configurar conexão PostgreSQL.
  Se o arquivo não existir, a inicialização falha em vez de criar um banco vazio.
- PostgreSQL: mantenha `DATABASE_URL` ou as variáveis `DB_*` existentes. Não há
  conversão para SQLite nem troca automática de banco.

```sh
docker run -d --name babybuddy --restart unless-stopped \
  --env-file /secure/babybuddy.env \
  -p 8000:8000 -v existing_babybuddy_config:/config \
  ghcr.io/jairomr/babybuddy:1.0.3
```

Exemplo de ambiente (preserve os valores existentes):

```dotenv
PUID=911
PGID=911
TZ=America/Sao_Paulo
ALLOWED_HOSTS=babybuddy.example.com
CSRF_TRUSTED_ORIGINS=https://babybuddy.example.com
SECURE_PROXY_SSL_HEADER=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

Para PostgreSQL, adicione a conexão existente, por exemplo
`DATABASE_URL=postgres://user:password@postgres-host:5432/babybuddy`.

Arquivos Nginx antigos no volume são preservados, mas não usados. TLS fica no proxy
externo, que deve sobrescrever X-Forwarded-Proto. Portas extras e configurações
Nginx personalizadas não são reproduzidas. Não existe `docker exec ... sh/bash`;
comandos de diagnóstico devem chamar `/opt/venv/bin/python` diretamente.

As versões 1.0.0–1.0.2 deste fork usavam `/data` e porta 8080. Nesse caso, monte o
volume correspondente em `/config`, ajuste a porta para 8000 e preserve a mesma
SECRET_KEY explícita. O banco PostgreSQL continua no mesmo servidor.
Voltar apenas a imagem não reverte migrations. Não há deploy automático de produção.

## Build e publicação

```sh
docker --context jatoba-docker build -f deploy/release/Dockerfile --target release \
  --build-arg VERSION=1.0.3 --build-arg REVISION="$(git rev-parse HEAD)" \
  -t ghcr.io/jairomr/babybuddy:1.0.3 .
```

A tag Git `v1.0.3` publica pelo GitHub Actions com token temporário. O Dockerfile
`deploy/k3s/Dockerfile` é exclusivo do ambiente de desenvolvimento/testes e não é
usado pela publicação. A validação do repositório usa `uv run`.

## Referências

- [Distroless](https://github.com/GoogleContainerTools/distroless)
- [Baby Buddy deployment](https://docs.baby-buddy.net/setup/deployment/)
- [LinuxServer Dockerfile](https://github.com/linuxserver/docker-babybuddy/blob/adab7a49346d44dc7c25536923e33cdc2004264f/Dockerfile)
- [LinuxServer initialization](https://github.com/linuxserver/docker-babybuddy/blob/adab7a49346d44dc7c25536923e33cdc2004264f/root/etc/s6-overlay/s6-rc.d/init-babybuddy-config/run)
