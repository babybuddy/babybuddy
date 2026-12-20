# 065 — Technical Plan

[Specification](spec.md) · [Tasks](tasks.md)

## Local implementation

1. Em custom_activities, calcular ocorrências por intervalo limitado de datas locais com uma função pura que recebe dias, hora, vigência e fuso IANA. ZoneInfo usa a primeira ocorrência de hora ambígua e o deslocamento anterior em lacunas de horário de verão.
2. Adicionar por migração Django uma agenda por criança e definição. Usar versão para rejeitar edições desatualizadas. A pausa conserva dias e horário. Persistir decisões por série e data local com restrição única. Evitar criar realizações futuras.
3. No serviço de aplicação, verificar acesso à criança, definição ativa e ocorrência válida. Em transação, serializar decisões concorrentes e vincular o início ao fluxo existente. Reutilizar a finalização atual. Preservar entradas avulsas e revisões históricas.
4. Expor gestão, consulta por período e ações por Django Ninja em /api/v2/custom-activities/ com schemas tipados, autenticação e permissões do catálogo. Manter contratos existentes. Clientes traduzem dias e horários e exibem as previsões retornadas pelo servidor.
5. Validar a agenda antes de integrar notificações. Se aprovadas, definir entrega e cancelamento para mudanças, pausas e ocorrências já atendidas.

## Validation

Testar domínio com datas fixas e serviços com relógio e persistência simulados. Estender .coveragerc.unit aos módulos novos e linhas alteradas, incluindo arquivos não executados. Executar uv run coverage run --rcfile=.coveragerc.unit -m unittest discover com a suíte unitária isolada e uv run coverage report --rcfile=.coveragerc.unit --fail-under=95 no escopo da feature. Separar integração Django, concorrência PostgreSQL, SQLite e inspeção visual.
