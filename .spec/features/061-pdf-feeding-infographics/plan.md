# 061 — Technical Plan

Domínio puro em reports/feeding_breakdown.py agrega linhas normalizadas existentes.
feeding_summary_queries inclui o detalhamento apenas quando solicitado pelo PDF,
reaproveitando consulta autorizada e conversão de unidades, sem nova consulta.
Renderizadores PDF usam somente o snapshot, sem persistência/HTTP no domínio.
Adicionar formatador localizado de duração e infográficos HTML/CSS vetoriais,
com compatibilidade para snapshots sem detalhamento. Nenhuma migração de banco.

Validar limites temporais/fuso, bilaterais, empate, ausência, valores inválidos,
porções, preferências, permissões e escape. Executar uv run em Docker isolado no
Jatobá, sem tocar containers ou bancos existentes. Renderizar PDF sintético pt-BR
e inglês e inspecionar todas as páginas; registrar comandos/cobertura e limitações.

A formatação de duração é injetada nos apresentadores de comparação existentes
somente pelo PDF; API web/Android mantém os textos anteriores e os mesmos cálculos.
O resumo mantém seu campo legado peak por compatibilidade, mas o PDF não imprime
a frase de blocos de seis horas nem um gráfico por hora. O módulo experimental de
horários foi removido; domínio, snapshot e dados existentes permanecem preservados.

Intercorrências: enriquecer cada registro do snapshot com campos de apresentação,
reutilizando a consulta autorizada já existente. O domínio mantém todas as entradas
dessa seção; o renderizador puro de HTML apresenta tabela escapada e cabeçalho
repetido entre páginas. Não adicionar endpoints nem alterar dados na produção.
