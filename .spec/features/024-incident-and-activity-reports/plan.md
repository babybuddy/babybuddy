# 024 — Technical Plan

Estender Report com namespace de app para autorizar ActivityEntry sem presumir core.
Serviço existente resolve criança e QuerySets, select_related evita N+1. Módulo
activity_events transforma registros em séries diárias sem consultar ORM. Nenhuma
migração ou endpoint novo: reutilizar GET Ninja reports com sessão/permissões.
Adicionar grupos de relatórios e escala de duração aos helpers do frontend, sem
alterar tema ou duplicar componentes. Testes unitários isolam ORM e contas;
integração verifica autorização, separação por criança e contrato Ninja.
Publicação isolada no Jatobá preserva maria-config e senha existente.
