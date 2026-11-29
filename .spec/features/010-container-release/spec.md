# Container Release

- Estado: concluída; imagem 1.0.3 publicada e manifest verificado no GHCR.
- Criada em: 2026-11-29.

Imagem `ghcr.io/jairomr/babybuddy:1.0.3` com frontend Nuxt compilado, Django e
worker de timers. Runtime distroless, sem uv, Node, shell, gerenciador de pacotes,
Nginx, Supervisor ou compilador. uv é ferramenta de build: pyproject.toml e uv.lock
são a fonte das dependências, instaladas com uv sync --frozen.

Preservar /config, /app/www/public, chave persistente, mídia e banco existente,
seja SQLite ou PostgreSQL. Não converter nem substituir banco automaticamente.
Migrations na inicialização, antes dos serviços, executadas sem root depois da
preparação das permissões. Driver psycopg2 compilado contra libpq do sistema.
LinuxServer é referência de compatibilidade, sem herdar sua imagem.

Aceite validado: testes unitários, cobertura 100% nos cinco módulos de runtime,
imagem com SQLite antigo clonado e PostgreSQL isolado, persistência e reinício,
HTTP/frontend/API/mídia, push Git/tag e publicação GHCR. Produção não foi alterada.
Histórico das versões anteriores e comandos de validação em tasks.md.
