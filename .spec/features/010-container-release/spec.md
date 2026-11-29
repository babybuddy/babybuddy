# Container Release

- Estado: concluída; imagem 1.0.1 publicada e verificada no GHCR.
- Criada em: 2026-11-29.

Publicar commits e imagem `ghcr.io/jairomr/babybuddy:1.0.0`, com migrations na
inicialização. Imagem única reúne interface Nuxt, Django e worker dos timers.
Banco e mídia persistem fora da imagem. Não implantar em produção nesta entrega.

Aceite: testes de inicialização/falha, smoke de imagem com banco vazio e reinício,
push Git e tag v1.0.0, publicação GHCR confirmada. Sem credenciais embutidas.
