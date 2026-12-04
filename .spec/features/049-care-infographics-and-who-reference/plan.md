# Technical Plan

Reutilizar tabelas WHO WeightPercentile/HeightPercentile, consultar somente idade/sexo necessários. Comparação numérica pura; serviço autorizado resolve unidade e perfil; apresentação gettext gera métricas e comparação tipadas aditivas, preservando paragraphs. Clientes apenas renderizam dados, sem repetir regras clínicas. CSS semântico local e widgets Material com temas existentes. PDF escapa todos os dados e mantém snapshots antigos.

Testes unitários com ORM/relógio mockados, casos de limite, ausência, unidades, idade corrigida, fallback de contrato e acessibilidade. Integração separada confirma API, relatório e PDF. Android: Docker Jatobá, sem modificar branding preexistente. Evidências em tasks.md.
