# 021 — Data-driven Reports

- Status: completed locally
- Created: 2026-11-30

## Problem and objective

O usuário rejeitou a apresentação dos relatórios: linhas antigas recoloridas não
explicam os dados. A visão geral é referência de qualidade, não um layout a copiar.
Criar visualizações novas por natureza do dado: crescimento, intervalos,
comparações diárias e horários registrados. Manter dados e permissões existentes.

## Requirements

- Intervalos: duração legível, registros individuais sem linha ligando pontos,
  resumo de mediana/menor/maior e detalhes ao selecionar. Não confundir ausência
  de registro com ausência de alimentação ou interpretar limites clínicos.
- Totais: barras por série com escalas explícitas; contagens e durações separadas.
- Crescimento: pontos/linhas proporcionais às datas e referências OMS opcionais.
- Padrões: faixas horizontais por dia com horários, sem tratar vazios como atividade.
- Filtros de período afetam a visualização e seus resumos. Datas/números/durações
  localizados; interação por teclado/toque; claro/escuro/mobile.
- Perfil da criança: menino/menina/não informado. Curvas OMS selecionadas pelo
  perfil; registros existentes continuam sem classificação até edição explícita.
- Preservar API/rotas clássicas, unidades canônicas, autenticação e dados.

## Acceptance criteria

- [x] Novas visualizações para todas as famílias de relatórios.
- [x] Sexo no perfil seleciona as curvas sem presumir valores antigos.
- [x] Testes unitários >=95%, integração e verificação visual.

## Medication integration and local data

Os relatórios usam MedicationTreatment/DoseAdministration do sistema de tratamentos
e calendário. Agrupam confirmações por tratamento e registros avulsos por nome/unidade,
sem misturar seus intervalos. Não inferem adesão ou doses perdidas. A permissão de
tratamentos controla o acesso aos vínculos.

SQLite local atualizado por leitura da API autorizada, com backup completo e sem
exclusão de registros locais. O perfil foi definido como menina por instrução explícita.
A API remota disponibilizou registros avulsos, sem exportar planos de tratamento.
Implementação validada localmente; publicação/deploy não realizados.
