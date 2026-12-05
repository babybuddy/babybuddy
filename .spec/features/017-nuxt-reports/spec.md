# 017 — Nuxt Reports

- Status: implemented locally
- Created: 2026-11-30
- Code reference: 344d70e6

## Objective and scope

Trazer relatórios para o Nuxt com uma experiência modernizada. O usuário esclareceu
que não é necessário reproduzir o sistema antigo: catálogo e cálculos servem de
referência, enquanto organização, apresentação e interações podem ser redesenhadas.

Inclui os 23 relatórios clássicos, agrupados em alimentação, sono, fraldas,
crescimento e outros cuidados; seleção de criança; API Ninja de leitura; períodos
rápidos, zoom, controles de séries, exportação e tabela. Mantém curvas OMS por sexo
e correção por prematuridade. Não altera banco, rotas clássicas ou contratos de
escrita. Publicação e deploy não foram realizados nesta entrega.

## Acceptance

- [x] Catálogo filtrado por permissão e endpoints autenticados por sessão Django.
- [x] Gráficos recebem JSON, sem executar HTML/JS vindo da API.
- [x] Navegação interna, temas, idioma/fuso ativos e estados vazio/erro/carregamento.
- [x] Controles por teclado, tabela e curvas de referência visualmente distintas.
- [x] Testes unitários >=95% do código novo/alterado e regressões relevantes.
- [x] Verificação desktop/mobile e claro/escuro registrada em tasks.md.

## Decisions

- Reutilizar cálculos existentes por retorno opcional de Figure, preservando o
  retorno HTML/JS usado pelo clássico; separar acesso/ORM do transporte Ninja.
- Usar Plotly Cartesian sob demanda como renderizador, com aparência, paleta e
  controles próprios do Nuxt. Retirar barras de ferramentas e seletores antigos.
- Usar linhas retas entre observações, sem spline que possa sugerir extremos
  não observados. Percentis ficam pontilhados e medições em destaque.
- Corrigir duas falhas identificadas: intervalo de alimentação associado ao
  registro errado; soma do sono atravessando vários dias e mudanças de UTC offset.
- Atalhos mostram a janela final do histórico, sem truncar a consulta ou a tabela.
  Distribuições sem datas não oferecem atalhos inoperantes.

## Outcome

Implementação local e documentação completas. Evidências, comandos e limites em
[tasks.md](tasks.md). O ambiente existente e seus volumes foram preservados;
a prévia usa uma cópia SQLite temporária com exemplos sintéticos separados.

## Subsequent update

A [feature 021](../021-data-driven-reports/spec.md) substitui o renderizador Nuxt
por componentes HTML/SVG por tipo de dado, exportação CSV e detalhes selecionáveis.
Referências OMS agora seguem o perfil da criança, com opção de desligar.
As decisões e evidências anteriores acima permanecem como histórico.
