# Container Release

Imagem: `ghcr.io/jairomr/babybuddy:1.0.0`, Linux amd64. Porta interna `8080`.
Inclui frontend Nuxt, Django, Nginx e worker de contagens regressivas.
Ao iniciar, executa `migrate --noinput`, `createcachetable` e
`collectstatic --noinput`; falha em qualquer etapa impede iniciar os serviços.
Não executa `makemigrations`, restaura snapshots nem cria senhas automaticamente.

```sh
docker run -d --name babybuddy --restart unless-stopped \
  --env-file /secure/babybuddy.env \
  -p 8080:8080 -v babybuddy-data:/data \
  ghcr.io/jairomr/babybuddy:1.0.0
```

Arquivo de ambiente (valores devem ser definidos no servidor):

```dotenv
SECRET_KEY=<stable-random-secret>
ALLOWED_HOSTS=babybuddy.example.com
CSRF_TRUSTED_ORIGINS=https://babybuddy.example.com
TIME_ZONE=America/Sao_Paulo
SECURE_PROXY_SSL_HEADER=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

Sem DATABASE_URL, SQLite fica em `/data/babybuddy.sqlite3`. Para PostgreSQL,
defina `DATABASE_URL=postgres://user:password@host:5432/database`. Fotos ficam
em `/data/media`; arquivos estáticos em `/data/static`. Volume precisa permitir
escrita por UID/GID 1000. Mantenha uma réplica na instalação SQLite.
Crie a primeira conta com:

```sh
docker exec -it babybuddy uv run --no-project python manage.py createsuperuser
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
docker --context jatoba-docker build -f deploy/k3s/Dockerfile --target release \
  --build-arg VERSION=1.0.0 --build-arg REVISION="$(git rev-parse HEAD)" \
  -t ghcr.io/jairomr/babybuddy:1.0.0 .
```

A tag Git `v1.0.0` aciona `.github/workflows/release.yml`, que publica no GHCR
com o token temporário do GitHub Actions. O pacote pode começar privado;
nesse caso o servidor precisa autenticar no GHCR para fazer pull.
