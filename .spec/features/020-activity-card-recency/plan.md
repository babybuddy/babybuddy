# 020 — Technical Plan

A projeção de leitura `dashboard/activity_recency.py` agrega Max(start/time) por
criança para os três tipos de atividade, verificando as permissões Django de cada
modelo. O dashboard mantém a autorização de acesso antes de chamar a projeção.
São no máximo três consultas adicionais, sem carregar todo o histórico em memória.

A API Ninja adiciona `latest_activities`, com schema tipado; não altera DRF,
modelos ou migrações. O componente reutilizável ActivityRecency apresenta o instante
mais recente do escopo e calcula tempo relativo com Intl, a partir do relógio do
servidor, sincronizado a cada atualização do dashboard. O relógio local é uma
dependência testada com fake timers. Desmontar o componente remove o intervalo.

Validar agregação, filtros e permissões em unitários com ORM simulado; confirmar
ORM real em banco de testes separado. Testar componente e composição do overview,
idiomas, fusos, futuro, vazio, mudança de criança e sincronização. Cobertura separada
de integração. Conferir interface local sem modificar os servidores existentes.

## Profile configuration and colors

Adicionar campos nullable no Child para minutos de alimentação/fraldas e meta
diária de fraldas. Validadores e CheckConstraints preservam positividade e exclusão
mútua. ChildIntervalFields apresenta escolhas visíveis no ChildForm compartilhado
pelo clássico e Nuxt. Ninja mantém autenticação/permissões do recurso children;
DRF preserva seus campos explícitos. Dashboard expõe configuração junto da criança.

Funções puras TypeScript calculam intervalo (1440 / meta) e estado (80% / 100%).
Componente de tempo utiliza tokens semânticos locais reutilizáveis, primário e
perigo do tema existente, amarelo do Android com variante escura. Nenhum token
global existente é alterado. DataForm reaproveita projeção genérica e oculta/limpa
o campo inativo, com validação final no servidor. Atualizar criança recarrega o
dashboard pelo fluxo existente de mutações.
