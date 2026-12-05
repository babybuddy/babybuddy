# 028 — Technical Plan

reports.pdf.domain agrega eventos normalizados sem Django. O adaptador de consultas
seleciona somente modelos permitidos e captura snapshot para reprodutibilidade.
reports.pdf.render usa WeasyPrint/Pango, HTML/SVG, textos escapados e formatos Django.
Os idiomas são derivados de settings.LANGUAGES. Fontes Noto cobrem CJK/hebraico;
texto RTL usa dir=rtl e fontes são incorporadas ao PDF.
PDFReport persiste pedido/estado/snapshot/arquivo; dispatcher lê pedidos duráveis
e envia identificadores ao Celery; worker assume pedido atomicamente e finaliza
somente sua tentativa. Tarefas abandonadas retornam à fila após lease limitado.
API Ninja com sessão e proteção CSRF em /api/v2/pdf-reports/; somente proprietário
com permissões atuais pode listar/baixar. Nuxt reutiliza contexto da criança e estilos.

Runtime: preservar supervisor Python existente, adicionar Valkey loopback com AOF,
worker concurrency=1 e dispatcher. Fontes TrueType e Valkey copiados de build stage;
nenhum shell/uv/npm no runtime. Snapshot/upgrades antes de publicação.

Referência upstream linuxserver/docker-babybuddy HEAD
72538bc01647dee817890b378d1e56f2956f9afc: Dockerfile e
root/etc/s6-overlay/s6-rc.d/init-babybuddy-config/run inspecionados em 2026-11-30.
Mantidos /config, /app/www/public, chave persistente, porta8000 e Nginx.

Medir módulos novos completos, alterações do supervisor, APIs e componentes Vue.
Mocks nas fronteiras ORM/rede/arquivos/relógio. Integração real medida separadamente.

WHO: reports.growth compartilha seleção/limites/conversão das curvas entre API e
snapshot PDF. BMI e perímetro cefálico usam CSVs oficiais diários incorporados;
peso/altura reutilizam tabelas OMS existentes. Fonte e hashes em reports/data/README.md.
A API verifica permissões de peso/altura para IMC, além do acesso à criança.
A feature 029 ampliou o cálculo para ±5 dias; consumidores reaproveitam essa regra.
