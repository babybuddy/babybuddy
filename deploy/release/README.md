# Container Release

Imagem: `ghcr.io/jairomr/babybuddy:1.0.2`, Linux amd64. Porta interna `8080`.
Inclui frontend Nuxt, Django, Nginx e worker de contagens regressivas.
Ao iniciar, executa `migrate --noinput`, `createcachetable` e
`collectstatic --noinput`; falha em qualquer etapa impede iniciar os serviços.
Não executa `makemigrations`, restaura snapshots nem cria senhas automaticamente.

```sh
docker run -d --name babybuddy --restart unless-stopped \
  --env-file /secure/babybuddy.env \
  -p 8080:8080 -v babybuddy-data:/data \
  ghcr.io/jairomr/babybuddy:1.0.2
```

Arquivo de ambiente (valores devem ser definidos no servidor):

```dotenv
SECRET_KEY=<stable-random-secret>
DATABASE_URL=postgres://user:password@postgres-host:5432/babybuddy
ALLOWED_HOSTS=babybuddy.example.com
CSRF_TRUSTED_ORIGINS=https://babybuddy.example.com
TIME_ZONE=America/Sao_Paulo
SECURE_PROXY_SSL_HEADER=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

PostgreSQL é obrigatório no container de produção. Configure `DATABASE_URL` com
um banco existente e credenciais que permitam aplicar as migrations. O driver
`psycopg2` compilado está incluído e usa a `libpq` do sistema; não instale drivers no servidor manualmente.
Sem configuração PostgreSQL, a inicialização falha em vez de criar SQLite.
O banco PostgreSQL tem sua própria persistência/backup, fora desta imagem.
Fotos ficam em `/data/media`; arquivos estáticos em `/data/static`. O volume
precisa permitir escrita por UID/GID 1000. Use uma instância deste container,
que inclui o worker; coordene migrations antes de escalar réplicas.
Crie a primeira conta com:

```sh
docker exec -it babybuddy python manage.py createsuperuser
```

O proxy HTTPS deve sobrescrever X-Forwarded-Proto; não exponha a porta interna
à internet quando confiar nesse cabeçalho. Para push, configure chaves persistentes
`WEB_PUSH_PRIVATE_KEY`, `WEB_PUSH_PUBLIC_KEY` e `WEB_PUSH_SUBJECT`.
A interface nova está na raiz; rotas Django existentes continuam acessíveis.

Antes de atualizar, faça backup do banco e da mídia. Migrations são aplicadas
no banco indicado pelo ambiente. Voltar somente a imagem não desfaz migrations;
se a versão anterior for incompatível, restaure o backup correspondente.
Nenhum dado ou segredo do ambiente de testes é incluído na imagem.

## Build e publicação

```sh
docker --context jatoba-docker build -f deploy/release/Dockerfile --target release \
  --build-arg VERSION=1.0.2 --build-arg REVISION="$(git rev-parse HEAD)" \
  -t ghcr.io/jairomr/babybuddy:1.0.2 .
```

A tag Git `v1.0.2` aciona `.github/workflows/release.yml`, que publica no GHCR
com o token temporário do GitHub Actions. O pacote pode começar privado;
nesse caso o servidor precisa autenticar no GHCR para fazer pull.

A imagem de release não contém nem executa uv. Python e dependências são
instalados no build (compilador e libpq-dev ficam apenas nesse estágio); runtime usa /opt/venv/bin/python e Gunicorn diretamente.
Configure SECRET_KEY explicitamente e mantenha seu valor estável. Variáveis do
container antigo, especialmente DJANGO_SETTINGS_MODULE, não devem sobrescrever
babybuddy.settings.container sem intenção. A imagem não lê /config/.secretkey
automaticamente e não gera uma chave diferente a cada inicialização.
