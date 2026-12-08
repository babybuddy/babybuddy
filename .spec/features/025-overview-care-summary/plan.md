# 025 — Technical Plan

Serviço dashboard/activity_summary separa consultas autorizadas da apresentação;
regra de interseção temporal calcula segundos em UTC com limites do dia local.
Router Ninja somente leitura herda autenticação de sessão, verifica permissões
no serviço e responde schemas tipados. Endpoint novo /api/v2/overview/activity-summary/.
UI DailyActivitySummary reutiliza useResource, AsyncState, ícones e tokens; consulta
por criança/dia e refresh do dashboard. UpcomingCare mantém estado recolhido por
grupo, cabeçalho com aria-expanded/controls e corpo v-show para preservar editores.
Uma instância compartilhada de CollapsibleCarePanel serve eventos e doses.
Nenhuma migração. Deploy preserva maria-config; backup antes de trocar imagem.
