# 062 — Technical Plan

Reference: [specification](spec.md).

## Artifacts first

Gerar duas propostas de PDF com a cópia real e consulta complementar autorizada.
Renderizar no Docker do Jatobá, converter as páginas em PNG e revisar cada página.
Corrigir diagramação antes de entregar. Conteúdo pessoal e artefatos ficam em
diretórios ignorados; especificação guarda apenas inventário agregado.

## Application integration

1. Acrescentar identificador validado `current`, `blue` ou `pink` ao pedido Ninja
   existente, com padrão `current` para consumidores antigos. Persistir em
   `PDFReport` por migração aditiva, preservando SQLite e PostgreSQL.
2. Manter `queries` como fronteira de persistência/autorização. Completar snapshot
   com tratamentos, confirmações, marcos e atividades sem inventar ausência quando
   faltar permissão. Reutilizar serviços existentes, evitando outro cálculo cliente.
3. Separar composição editorial, tokens dos temas e ilustrações SVG do domínio.
   O renderizador atual continua disponível; novos temas usam o mesmo snapshot.
4. Acrescentar três escolhas visuais acessíveis ao formulário PDF Nuxt, com
   rótulos traduzidos, teclado e estado selecionado. Não mudar tema global do app.
5. Snapshot de versões anteriores precisa continuar renderizável. Geração e
   download devem rever permissões, conforme contrato atual. Não buscar imagens
   externas durante a renderização nem expor o PDF por URL pública.

## Validation

Testes determinísticos para seleção/persistência do tema, fallback antigo,
permissões, escape, durações, denominadores, falta de unidade e distinção dos
estados de dose. Mock de fila, relógio, arquivos e persistência nas unidades.
Medir todos os módulos de produção novos/alterados em configuração específica
de cobertura, mínimo 95%, com `uv run --frozen coverage run` e `coverage report`.
Comandos e cobertura medida constam em tasks.md. Django/migrações e PDF real têm testes de
integração próprios. Build/testes em Docker no Jatobá.

Revisão visual: todas as páginas de cada paleta, impressão em cinza, nomes e notas
longos, textos traduzidos, ausência de dados, períodos 7/30/90 dias. Texto extraído
não substitui inspeção de PNG. Registrar comandos e resultados em tasks.md.

## Annual periods and sleep clock

`options.py` centraliza temas e limite de 365 dias. API Ninja valida valores
tipados; serviço valida novamente e persiste tema/snapshot. Restrições do modelo
e migração mantêm relatórios antigos com `current`. A agenda é consultada em
blocos de 31 dias, respeitando o limite do serviço compartilhado existente.

`sleep_pattern.py` calcula médias circulares sem Django. `sleep_queries.py`
aplica permissão e busca a janela independente de 90 dias. `sleep_clock.py`
apresenta o resultado traduzido, com sol/lua e arcos rotulados. Ambos os
renderizadores reutilizam esse mesmo serviço e resultado, sem recalcular no
cliente. Temas novos usam template Django, vetores locais e curvas OMS existentes.
