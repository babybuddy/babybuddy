# 039 — Care Reporting Summary

Status: in progress. Created: 2026-11-30.

Melhorar a organização visual e as informações úteis na visão geral web, relatórios
e PDF, conforme prioridade confirmada pelo usuário. Preservar ações e tema.
Resumo alimentar compartilhado: contagens, tempo de peito, volume/peso separados,
alimentos usados e média de notas acompanhada do número de avaliações. Não somar
unidades desconhecidas nem tratar falta de registro como ausência de cuidados.
Visão geral mostra primeiro os números do dia; relatórios agrupam links por assunto;
PDF apresenta resumo e tabelas legíveis com cabeçalhos repetidos entre páginas.
Sem migração de dados ou alteração do aplicativo Android nesta etapa web.

Aceite: permissões e criança/período corretos, dados legados preservados, traduções,
estados vazio/erro/loading, testes unitários >=95%, integração e inspeção visual
claro/escuro desktop/mobile e PDF renderizado.

O relatório dedicado `feeding-foods` reúne alimentos e preferências com um único
filtro de período; os gráficos existentes mantêm suas rotas. Destaques mostram
maior frequência, maior média de estrelas com número de avaliações, e maiores
quantidades de peso e volume separadamente. Empates são preservados. Quantidade
registrada não é apresentada como consumo confirmado. Visões compactas mostram
até cinco alimentos; o relatório completo e PDF incluem todos.
