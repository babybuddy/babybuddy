# Container Release — Plan

## Arquitetura final — 1.0.3

Imagem final `gcr.io/distroless/python3-debian13`, fixada por digest. Construção
separada do runtime: `uv sync --frozen --no-dev` usa pyproject.toml/uv.lock e cria o virtualenv com o Python Debian 13 e compila
psycopg2 contra libpq. Um estágio Debian limpo resolve e baixa libpq5 com suas
dependências via APT; extrai os pacotes e transfere somente suas bibliotecas para
o runtime. Não há descoberta por ldd, cópia do sistema inteiro ou ferramentas de
build na imagem final. Node compila o frontend em estágio próprio.

O entrypoint Python preserva /config/.secretkey, prepara permissões PUID/PGID
(padrão 911), abandona root e executa migrations/cache/collectstatic. Falhas impedem
iniciar os serviços. Um gerenciador Python executa Gunicorn e worker de timers,
propaga encerramento e termina se um serviço falhar. Nenhuma chamada a shell,
runuser, Nginx ou Supervisor. Módulos independentes para ambiente, processos,
WSGI e mídia; regras de negócio e contratos API permanecem nos apps existentes.

Aplicativo em /app/www/public; SQLite existente em /config/data/db.sqlite3,
mídia em /config/media e estáticos em /config/static. PostgreSQL configurado por
DATABASE_URL ou DB_* é preservado; sem conversão automática e sem criar SQLite
vazio na ausência do banco antigo. Frontend e estáticos servidos por WhiteNoise;
mídia transmitida por Django com validação do caminho resolvido. HTTP na porta 8000.

Compatibilidade baseada na implementação LinuxServer, revisão
adab7a49346d44dc7c25536923e33cdc2004264f, sem herdar sua imagem. Arquivos Nginx
persistentes são mantidos, mas não usados. TLS continua no proxy externo.

## Validação e publicação

Unidades com mocks em subprocess, filesystem, ambiente, sinais e respostas HTTP;
cobertura medida separadamente por módulo, mínimo 95%. Integração com PostgreSQL
isolado e cópia do volume SQLite antigo; comparar registros, chave, mídia e hashes
de senhas. Inspecionar ferramentas ausentes no runtime, HTTP/frontend/API/mídia,
permissões e encerramento/reinício. Banco original não é alterado pelos testes.

Publicação por tag Git via Actions/GITHUB_TOKEN temporário. Verificar resultado
real do workflow e manifest GHCR. Não implantar automaticamente em produção.
