# 019 — Growth and Care Insights

- Status: completed locally
- Created: 2026-11-30

## Objective and scope

Implementar agora as sete melhorias solicitadas sobre os relatórios Nuxt da feature 017:
curvas OMS de peso/altura integradas e opcionais (#975), perímetro cefálico (#974),
unidades explícitas (#961), horário opcional da pesagem (#863), IMC derivado (#777),
tempo diário de extração (#748), volume por ocorrência de alimentação (#827).
Fontes: issues https://github.com/babybuddy/babybuddy/issues/975 (e números acima),
modelos/formulários core e relatórios existentes, tabelas oficiais OMS.

## Requirements and decisions

- Referência OMS desligada/meninos/meninas nos três relatórios de crescimento.
  IDs antigos permanecem acessíveis pela API; menu oferece uma entrada por medida.
- Preferências individuais: peso kg/g/lb, comprimento cm/in e temperatura °C/°F/K.
  Entrada e exibição seguem o perfil; persistência usa kg/cm/K e a coluna `unit`
  identifica a unidade do valor armazenado. Não registra a unidade originalmente digitada.
  Migração preserva números históricos com unidade desconhecida. Conversão explícita
  oferece prévia, snapshot JSON e aplicação transacional/idempotente.
  Gráficos e curvas OMS usam a mesma unidade de exibição; medidas desconhecidas ou
  inválidas ficam numa tabela explicativa, fora do cálculo.
- Pesagem mantém data e adiciona horário opcional. Não inventar meia-noite para dados
  históricos. Várias pesagens do mesmo dia permanecem visíveis.
- IMC usa cada peso válido e a última altura válida registrada no mesmo dia (maior ID).
  Não escreve IMCs duplicados; série calculada separada dos registros manuais.
  Cálculo requer permissões de visualizar peso e altura além de IMC/criança.
- Extração: minutos reais por dia no fuso ativo, repartindo sessões à meia-noite,
  incluindo mudanças de horário de verão.
- Alimentação: alternar tipo/ocorrência. Ocorrências ordenadas pelo término e ID,
  agrupadas pelo dia local do término, como o relatório anterior; não inferir volumes
  ausentes, mas manter sua posição na sequência. Unidade é a originalmente registrada.
- Preservar autenticação por sessão, contratos DRF e rotas clássicas.

## Acceptance

- [x] Sete comportamentos implementados e localizados.
- [x] Migração aditiva verificada em cópia de banco existente.
- [x] Testes unitários >=95% no código novo/alterado, integração separada.
- [x] Verificação visual desktop/mobile claro/escuro e formulários.

## Subsequent update

A [feature 021](../021-data-driven-reports/spec.md) substitui o renderizador Nuxt
por componentes HTML/SVG por tipo de dado, exportação CSV e detalhes selecionáveis.
Referências OMS agora seguem o perfil da criança, com opção de desligar.
As decisões e evidências anteriores acima permanecem como histórico.
