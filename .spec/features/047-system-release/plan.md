# System Release — Technical Plan

Validar o conjunto atual; corrigir apenas bloqueios de empacotamento/validação.
Versionar servidor e app como 3.1.0, mantendo API v2 e identidade Android.
Publicar branches existentes e tags novas, sem reescrever histórico remoto.
O workflow Container Release publica GHCR e aciona Easypanel; Flutter Releases
valida e publica APK, Windows e iOS sem assinatura. Conferir jobs e arquivos.

O módulo Django audit precisa integrar o contexto Docker e o estágio runtime;
não mudar Nginx, uv no build, runtime distroless ou contratos de /config.
Referência upstream inspecionada antes da correção: linuxserver/docker-babybuddy
72538bc01647dee817890b378d1e56f2956f9afc, Dockerfile e
root/etc/s6-overlay/s6-rc.d/init-babybuddy-config/run. Mantêm Nginx, /config/data,
/config/media, /config/.secretkey e migrate. Babybuddy upstream
1638cfb02e2681c5a0c2f24fdf8d20048fda995a não contém Dockerfile;
Procfile.sh aplica migrate e inicia Gunicorn.

Upgrade testado em volume sintético inicializado pela imagem anterior, com
criança sentinela e chave persistente. Nunca usar banco da família nos testes.
