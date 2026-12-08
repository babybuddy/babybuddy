# Technical Plan

Agregação alimentar pura em reports.feeding_summary; consultas e conversão conforme
preferências em reports.feeding_summary_queries. Ninja fornece contrato tipado de
leitura com sessão e permissões explícitas, compartilhado por resumo diário e
relatório de período. Snapshot PDF captura o mesmo resumo, mantendo permissões e
compatibilidade com snapshots antigos. Renderer próprio para tabela alimentar.
Componente Vue reutilizável exibe os resultados com tokens existentes e formatação
localizada. Sem mudança de tokens globais ou remoção de atalhos.

Validação: fronteiras ORM/relógio mockadas, casos de unidades/avaliações e fuso,
integração Ninja/SQLite, regressões dos relatórios, cobertura por feature, browser
e PNGs de PDF com vários alimentos e páginas. Dados somente sintéticos.
