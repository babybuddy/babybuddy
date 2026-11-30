# 021 — Technical Plan

Usar os valores calculados pela API como entrada, sem reutilizar o layout Plotly
no novo renderizador. Adaptadores puros TypeScript produzem pontos, faixas e
resumos. Componentes Vue/SVG e controles HTML oferecem geometria responsiva,
seleção acessível, escalas visíveis e exportação. Reutilizar tokens e componentes
compartilhados; não alterar o tema global.

As consultas/permissões permanecem em reports.services. Child.sex é campo Django
aditivo com choices e default vazio; ChildForm o apresenta em botões. API retorna
metadados de referência selecionada/ausente. O novo cliente pede referência auto;
parâmetros explícitos antigos continuam aceitos para compatibilidade.

Testar adaptadores com dados irregulares, vazios, referências e múltiplas unidades;
componentes com requisições/exportação simuladas. Testar escolhas do perfil,
referências e persistência separadamente. Verificação browser usa cópia local
com dados existentes, com sexo definido pelo usuário e conversão explícita das medidas históricas usando
as unidades confirmadas (kg/cm/°C), preservando backup.

## Implemented boundaries

- `reports/event_history.py`: intervalos reais e blocos repartidos à meia-noite.
- `reports/medication_care.py`: consulta autorizada e transformação das administrações;
  confirmação vinculada ao tratamento existente, sem criar um segundo sistema.
- `reportData.ts`, `medicationReports.ts`, `reportExport.ts`: adaptadores e exportação CSV.
- `DataSeriesReport`, `ValueBars`, `PatternReport`, `MedicationReport`: apresentação
  nativa HTML/SVG com seleção, detalhes, período e tokens existentes.
- `babybuddy/local_snapshot_merge.py`: merge transacional restrito ao sandbox local,
  preservando campos ausentes da origem, contas e preferências; sem exclusões.
- Migration 0048 adds Child.sex without guessing historical values. Legacy API
  serializers remain unchanged; the workspace uses ChildForm.
