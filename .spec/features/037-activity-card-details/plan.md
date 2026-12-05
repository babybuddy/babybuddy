# Technical Plan

Consulta por tipo com permissões, criança e limite no relógio atual. Ninja
GET /api/v2/overview/latest-activities/ usa autenticação de sessão. Cards reutilizam
ActivityRecency e projeção de registros. useSelectedChild preserva seleção em
localStorage por usuário, com fallback para primeira criança acessível.
