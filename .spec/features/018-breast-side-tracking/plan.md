# 018 — Technical Plan

Reference: [specification](spec.md).

## Implemented solution

- Adicionar campo opcional `last_breast` a Feeding e campos opcionais
  `left_amount`/`right_amount` a Pumping; confirmar nomes e precisão ao implementar.
- Manter `amount` como total compatível. Uma migração aditiva deve preservar
  SQLite/PostgreSQL e deixar os lados antigos desconhecidos, sem rateio automático.
- Expressar validação de lados e cálculo do total em regras reutilizáveis sem
  dependência HTTP. Serviços de aplicação coordenam validação e persistência;
  views/schemas apenas autenticam, validam entrada, invocam e apresentam resultados.
- Usar modelos, constraints, QuerySets e transações Django nas fronteiras de
  persistência. Atualizar lado e total atomicamente. Consultas do resumo filtram
  amamentações autorizadas por criança e ordenam por término e identificador.
- Inspecionar `dashboard/workspace/resources.py`, `form_projection.py`,
  `catalog.py`, `api_v2/workspace.py` e `api_v2/dashboard.py` antes de definir
  os pontos exatos de integração. Reutilizar RecordEditor/DataForm e componentes
  de escolhas; não criar fluxo paralelo para alimentação ou extração.
- Compor qualquer novo endpoint em `api_v2/api.py`, namespace `api-v2`,
  sob `/api/v2/`. Aplicar sessão, CSRF e permissões explícitas.

## Impacts

- Auditar todos os escritores: Nuxt, formulários clássicos, DRF, admin,
  importação e conversão de timers. Definir como uma alteração apenas do total
  preserva o contrato legado sem deixar lados inconsistentes.
- Preservar exportações e importações existentes; avaliar inclusão aditiva dos
  novos campos e testar ida e volta, sem tornar campos novos obrigatórios.
- Relatórios e timelines continuam com uma sessão e um total. Novas séries
  analíticas por lado não são necessárias para esta primeira entrega.
- Internacionalização via catálogos Django, componentes e tokens compartilhados;
  nenhuma indicação de lado deve depender exclusivamente de cor.
- Sem alteração de runtime, implantação ou contratos de volumes.

## Implementation sequence

1. Inspecionar no navegador alimentação e extração clássicas; registrar campos,
   escolhas, padrões, tags, ações rápidas e comportamento móvel.
2. Resolver precisão e política de edição por clientes legados; revisar contratos.
3. Implementar regras, modelos, migração e testes de preservação de dados.
4. Integrar aplicação, schemas/API e projeções de formulários/resumo.
5. Implementar controles e apresentação Nuxt, traduções e testes unitários.
6. Validar integração, relatórios e aparência; atualizar evidências e status.

## Validation strategy

Testar regras reais com mocks/fakes apenas nas fronteiras (repositórios e relógio
quando aplicável). Cobrir ausência de valores, zero, negativos, combinações de
métodos, coerência do total, ordenação, autorização e falhas de gravação.

Antes da implementação, definir suite e configuração de cobertura incluindo todos
os arquivos de produção novos/alterados, inclusive código não executado. Usar
`uv run coverage run --rcfile=<feature-config> -m pytest <unit-suite>` e
`uv run coverage report --rcfile=<feature-config> --fail-under=95`, substituindo
os parâmetros pelos caminhos reais e registrando comandos/resultados em tasks.md.
Frontend: testes e cobertura via `uv run npm --prefix frontend ...`, com o comando
real definido conforme a configuração vigente. Exigir 95% no escopo alterado,
sem usar cobertura de integração para cumprir o limite.

Separadamente, testar migração com registros existentes, constraints/transações,
rotas, CSRF e contratos DRF em SQLite e PostgreSQL. Validar totais nos relatórios
e edições pelos escritores legados. Registrar telas e estados realmente vistos
no navegador em pt-BR/inglês, desktop/mobile e claro/escuro.

## Risks and technical follow-ups

A maior fronteira é a coerência entre campos por lado e escritores que conhecem
apenas amount. Não publicar a feature sem uma política explícita e regressões.
O tipo FloatField atual também exige avaliar arredondamento sem alterar
silenciosamente o histórico. Inspeção estática de modelos realizada; integração
detalhada e comparação visual ainda pendentes.

## Concrete integration

`core/breast_side.py` contains pure rules. `breast_side_models.py` adapts validation
errors and enforces save invariants, including partial updates. Models add nullable
fields and check constraints in migration 0044. `breast_side_forms.py` adds shared
form behavior; classic, admin, timers and Ninja workspace use these forms.
DRF serializers retain their published fields and explicitly handle legacy writes.
Import resources apply the same compatibility rule before binding model fields.

`dashboard/breast_side.py` queries by `-end, -pk` without the dashboard history
limit and formats localized side details. The dashboard's existing access guard
and workspace model permissions remain in place; feeding/pumping now additionally
require child visibility. No per-child ownership model exists in this repository:
child access follows Django's existing global `core.view_child` permission.

Nuxt `breastSide.ts` derives visible fields and outgoing values; DataForm and
ChoiceButtons keep native one-tap radios, keyboard semantics and semantic colors.
`BreastfeedingSummary` renders authorized child summaries. RecordEditor caches
its field projection so save/loading/error rerenders cannot reset entered data.
No shared theme tokens, deployment configuration or report aggregation changed.
