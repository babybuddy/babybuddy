# 022 — Technical Plan

Referências: [especificação](spec.md) e [tarefas](tasks.md).

## Proposed solution

Proposta incremental em uma app Django `custom_activities`, sem ampliar o arquivo
central de modelos com toda a lógica dinâmica. Reutilizar componentes do workspace
Nuxt e os pontos de integração existentes. Não criar tabelas/colunas em tempo de
execução para cada atividade cadastrada.

### Data model

| Model                | Responsibility                                                                                                  |
| -------------------- | --------------------------------------------------------------------------------------------------------------- |
| `ActivityCategory`   | Nome, chave normalizada única, estado arquivado e versão para concorrência.                                     |
| `ActivityDefinition` | Identidade estável, tipo atual, nome/chave normalizada, descrição, ícone, estado e revisão atual.               |
| `ActivityRevision`   | Revisão imutável: atividade, número, referência ao tipo original, nomes e definição validada dos campos/opções. |
| `DevelopmentArea`    | Cadastro próprio de área: nome/chave única, descrição, ícone, estado e versão.                                  |
| `ActivityEntry`      | Criança, atividade/revisão, início, duração opcional, notas, valores, autoria e datas de criação/alteração.     |

Após a referência Kinedu, incluir na revisão a ficha orientativa: objetivo,
materiais, passos ordenados, cuidados, URL de referência, idade mínima/máxima em
meses (opcionais) e duração sugerida. Validar limites não negativos e mínimo <= máximo;
duração sugerida positiva quando presente. Áreas de desenvolvimento são cadastros próprios em `DevelopmentArea`, vinculados
por relação múltipla à revisão e preservados também em snapshot de nomes/IDs.
Categorias e áreas permitem cadastro independente pelo usuário.

Esses metadados pertencem à revisão imutável, junto ao esquema dos campos, preservando
a ficha disponível quando houve o registro. Lista de catálogo consulta revisão atual;
detalhe histórico usa revisão registrada. Nunca copiar duração sugerida para duração real.
Preferir texto simples/estrutura de passos em vez de HTML livre. Aceitar referências
HTTP(S) validadas, sem buscar URLs no backend ou incorporar conteúdo remoto automaticamente.
Para filtros de área, preferir relação normalizada de revisão/área se JSON comprometer
portabilidade ou consulta; decidir com teste SQLite/PostgreSQL antes de fixar migração.

Usar `JSONField` para esquema de campos na revisão e valores na ocorrência, com
validação explícita e compatível com SQLite/PostgreSQL. Decimal é representado em
formato canônico sem perda de precisão; apresentação localizada fica na interface.
IDs de campo/opção são gerados no servidor e persistem entre revisões.

Restrições: unicidade de nome normalizado, número de revisão por atividade e término nulo ou posterior/igual ao início. Validar coerência entre atividade e revisão na aplicação, sem confiar
no cliente. Referências ao tipo/atividade/revisão usam proteção contra exclusão.
A política ao excluir criança deve seguir a política existente e ser testada explicitamente.
Índices propostos: criança/início e atividade/criança/início. Avaliar consulta por tipo
via revisão com volume representativo; não indexar todo JSON preventivamente.

### Responsibilities and dependency direction

- `domain.py`: validação pura de formatos, obrigatoriedade, opções, IDs e duração;
  recebe horário atual como argumento, sem ORM ou HTTP.
- `services.py`: casos de uso, permissões, seleção da revisão, criação/edição,
  arquivamento e transações. Usa domínio e ORM Django; não depende de Nuxt ou Ninja.
- `queries.py`: histórico paginado e recência, sempre com filtro de autorização antes
  de contagens/agregações. Compartilhar consultas entre resumo e API.
- `models.py`: persistência, constraints e relações. Forms usam validadores compartilhados;
  ninguém deve reimplementar regras divergentes no frontend.
- `api_v2/custom_activities.py`: schemas tipados, autenticação, tratamento de entrada,
  chamada aos casos de uso e respostas. Registro em `api_v2/api.py`, namespace `api-v2`.
- Componentes Nuxt: editor de definição, formulário dinâmico e lista/histórico, reutilizando
  `FormField`, escolhas diretas, componentes de listas e ícones compartilhados.

Publicar revisão e trocar referência atual em `transaction.atomic`. A requisição envia
versão esperada; atualizar condicionalmente para detectar conflito também no SQLite,
sem depender apenas de `select_for_update`. Novo registro envia revisão esperada;
se a definição mudar enquanto o formulário estiver aberto, retornar conflito recuperável,
preservar os valores e pedir revisão. Edição histórica mantém sua revisão original.

### Future API proposals (not the delivered contract)

Prefixo `/api/v2/custom-activities/`, com sessão Django, CSRF e usuário ativo:

- `types/`: listagem e criação; `types/{id}/`: edição/arquivamento e exclusão protegida.
- `definitions/`: listagem e criação; `definitions/{id}/`: detalhe e atualização versionada.
- `definitions/{id}/revisions/{revision}/`: formulário histórico autorizado, somente leitura.
- `entries/`: criação e histórico; `entries/{id}/`: detalhe, edição e exclusão.
- `latest/`: última ocorrência por criança/atividade, independente da página atual.

`definitions/` também é o catálogo: busca por nome e filtros por tipo, área e faixa
etária, com paginação. Schema da ficha separa campos de orientação dos campos de resposta.
O filtro etário é explícito; sem faixa cadastrada não significa adequação universal.
Não criar recomendador, diagnóstico ou cálculo de progresso infantil nesta entrega.

GET/POST nas coleções; GET/PATCH/DELETE nos recursos quando aplicáveis. Arquivamento
via PATCH. Respostas incluem IDs estáveis, versão e capacidades autorizadas. Schemas
discriminados para definições de campo e validação de valores contra a revisão;
não aceitar payload arbitrário como substituto de validação. Duração realizada derivada dos timestamps com precisão de segundos,
datas ISO 8601 com offset, filtros de período documentados como início inclusivo/fim exclusivo.
Listagem limitada/paginada com ordenação por início e ID; definir limites concretos.
Erros: validação por campo, autenticação/permissão, recurso ausente e conflito de versão.
Confirmar códigos HTTP conforme convenções Ninja existentes e testar contrato.

Permissões Django `view/add/change/delete` distintas para os três recursos editáveis.
Arquivar exige `change`; publicar campos exige `change_activitydefinition`. Consultar
esquema necessário ao registro pode ser permitido com criação de ocorrência, sem conceder
edição do catálogo. Respostas de ocorrência incluem o esquema histórico necessário à
sua leitura. Definir/testar matriz completa, inclusive usuários somente leitura, conta
expirada e ID inexistente. Não presumir permissões DRF nem novo isolamento por família.

## Impacts

- Migrações aditivas e registro da app; nenhuma conversão de atividades nativas.
  Tipos iniciais só serão semeados após resolver a decisão da especificação.
- Integrar `dashboard/read_model.py`, fontes do histórico e projeção do workspace de
  maneira explícita; preservar schemas existentes com extensões aditivas.
- Recência nova não deve duplicar consultas por card nem depender de limite de histórico.
  Itens arquivados ficam fora dos atalhos, mas permanecem consultáveis.
- Localização via mecanismos Django já usados para a interface; conteúdo digitado pelo
  usuário é preservado. Datas, números, plurais e durações seguem idioma/fuso ativos.
- Reutilizar tokens existentes. Ícones explícitos para tipos sugeridos, com alternativa
  neutra apropriada para tipos livres; escolhas por catálogo, sem SVG arbitrário.
- Relatórios avançados, exportação/importação e webhooks não são
  implicitamente suportados. Registrar lacunas na documentação antes da entrega.
- Nenhuma alteração de imagem, Nginx, volumes, portas ou contratos de deployment.
  Validar upgrade sobre cópia de banco existente; rollback de código não deve apagar tabelas.

## Implementation sequence

1. Resolver decisões de produto e limites; concluir contratos e matriz de permissões.
2. Inspecionar telas clássicas relacionadas (notas, atividade com duração e categorias)
   no navegador e registrar padrões aplicáveis antes de modificar o Nuxt.
3. Implementar domínio/modelos/revisões/migrações e testes unitários.
4. Implementar serviços, conflitos, consultas e API; testar permissões e integração.
5. Implementar tipos, atividades, editor de campos, prévia e registro no frontend.
   Incluir catálogo, filtros, ficha orientativa e ação de registrar realização.
6. Integrar histórico, filtros, resumo e recência; localizar e verificar acessibilidade.
7. Medir cobertura, executar regressões e validar visualmente; atualizar documentação.

## Validation strategy

Planejar `.coveragerc.custom-activities` com todos os módulos novos e linhas alteradas
nos pontos compartilhados, incluindo código não executado. Estender `.coveragerc.unit`
sem relaxar o gate existente. Relatório específico não pode ser ocultado pela média global.

Comandos propostos, a ajustar aos módulos efetivamente criados:

```sh
uv run coverage run --rcfile=.coveragerc.custom-activities -m django test custom_activities.tests.unit --settings=babybuddy.settings.test
uv run coverage report --rcfile=.coveragerc.custom-activities --fail-under=95
uv run npm --prefix frontend run test:coverage
uv run npm --prefix frontend run typecheck
uv run npm --prefix frontend run build
```

Confirmar módulo de settings de testes antes de executar. Configurar escopo Vitest incluindo
componentes e bibliotecas alterados, não apenas helpers. Mocks/fakes: ORM, relógio e limites
externos; manter regras reais sob teste. Cobrir sucesso, falhas, valores ausentes, zero/falso,
revisões antigas, conflitos, arquivo/exclusão, permissões e paginação.

Integração separada: constraints, transações, roteamento, sessão/CSRF, migrações, SQLite e
PostgreSQL, preservação de registros e compatibilidade `/api/`. Inspeção visual: todas as
novas telas em claro/escuro, desktop/celular, pt-BR/inglês, estados vazio/carregando/erro,
foco, seleção, desabilitado, validação e formulário histórico. Registrar evidências reais.

## Risks and technical follow-ups

- JSON sem validação/versionamento corromperia o significado histórico; revisão imutável
  é parte central da primeira entrega, não uma melhoria posterior.
- Reclassificação histórica precisa ser explícita na interface e filtros.
- Repositório tem trabalho local de outras features; reavaliar arquivos e numeração de
  migração no início da implementação, preservando alterações existentes.
- Lista grande de atividades pode exigir pesquisa e paginação no seletor; manter atalhos
  diretos para listas pequenas. Medir consultas com volume representativo.
- Catálogo editorial inicial exige conteúdo próprio/autorizado e revisão de adequação;
  a referência fornecida não autoriza copiar seu conteúdo nem inferir faixas etárias.

### Category naming refinement

Na interface, apresentar `ActivityCategory` como **Activity category**, traduzido para
**Categoria de atividade**, distinguindo-o de categorias de tags e áreas de desenvolvimento.
A proposta de oito categorias iniciais está na especificação; não restringir o domínio
a um enum dessas categorias. Se aprovado o preenchimento inicial, usar chaves estáveis
e rótulos traduzíveis, mantendo renomeações do usuário e evitando recriação de categorias
arquivadas em upgrades. Filtros e seletores exibem categoria principal e áreas separadamente.

## Android implementation and initial foundation

O primeiro incremento implementa `domain.py`, `models.py` e `0001_initial.py`.
A app está registrada e o escopo unitário foi estendido. Naquela fase não havia endpoints nem interface de escrita: a integração das regras de validação,
normalização de nomes e publicação imutável com serviços ainda é necessária.
Os modelos oferecem constraints estruturais; não declarar imutabilidade garantida
contra escrita ORM direta nesta fundação. Nenhum dado inicial foi semeado.

Android inspecionado em `/home/jairomr/projetos/babybuddy-for-android`, commit
`b969d8d`, com fluxo em `mobile/lib/features/care/api_care_store.dart` e
`care_editor.dart`. Hoje `start` grava `core.Timer` via workspace, retoma timers
do servidor e `save` envia início/fim e consome o timer. A nova atividade usa
identidade própria e revisão histórica; reproduzir a mecânica visual, sem codificar
ID de atividade dentro de nomes de timers nativos ou interferir em `CareKind`.

Próximos contratos: catálogo/áreas/categorias, iniciar realização com UUID persistido,
listar em andamento, finalizar por ID com término explícito e versão esperada.
Mesmo UUID e payload devem retornar a mesma realização; outro payload deve conflitar.
Servidor valida sessão/CSRF/permissões e calcula duração. Finalizar com sucesso
não deve aparecer como falha se a leitura seguinte falhar. Resolver concorrência
com update condicional e transações; não depender apenas do bloqueio SQLite.

No Android, criar módulo `custom_activities` com cliente/repositório, estado e telas.
Reutilizar a sessão do `BabyBuddyApi`, `SessionStorage` e padrões de erro/tema/localização.
Persistir request ID, término pendente e rascunhos por servidor/usuário/criança.
Recuperar realizações abertas no servidor; relógio visual deriva de início persistido,
não de contador em memória. Invalidar respostas de sincronizações antigas após ações.

Plano Android correspondente: `.spec/features/015-custom-activity-timers/` no projeto
irmão. Builds, formatação e testes Android serão exclusivamente em Docker no Jatobá,
com destino isolado, recursos limitados e backend sintético. Não usar banco familiar.
Nenhum build/teste Android foi necessário nesta fase porque só seu plano foi alterado.

## Implemented web architecture — 2026-11-30

O incremento atual mantém consultas e casos de uso coesos em `services.py`;
não cria `queries.py` vazio. Domínio puro valida schema/respostas e períodos;
serviços coordenam permissões, ORM e transações. API Ninja apenas valida entrada,
chama serviços e converte resultados/erros. Alterações versionadas usam UPDATE
condicional; revisões são snapshots históricos. IDs de campos/opções são UUIDs
gerados pelo editor e validados no domínio, preservados ao editar.

Contrato efetivamente entregue sob `/api/v2/custom-activities/`:

| Method | Path                   | Behavior                                                             |
| ------ | ---------------------- | -------------------------------------------------------------------- |
| GET    | `/`                    | Catálogo e capacidades autorizadas                                   |
| POST   | `catalog/{kind}/`      | Cria categoria/área                                                  |
| POST   | `catalog/{kind}/{pk}/` | Edita/arquiva com versão esperada                                    |
| POST   | `definitions/`         | Cria atividade e revisão                                             |
| POST   | `definitions/{pk}/`    | Edita/arquiva e publica revisão                                      |
| GET    | `entries/`             | Histórico/andamento, filtros criança/atividade/status, páginas de 30 |
| POST   | `start/`               | Inicia com UUID e timestamp explícitos                               |
| POST   | `entries/{pk}/finish/` | Finaliza com versão, término, notas e respostas                      |

Todas as rotas herdam sessão Django; escritas exigem CSRF. Permissões view/add/change
são verificadas por recurso; realizações também exigem `core.view_child`.
Não há DELETE neste incremento. Erros 403/404/409/422 seguem permissões, ausência,
conflito e validação; erros de negócio usam o envelope `errors.__all__` do workspace.

Nuxt compartilha editor de catálogo, editor visual de campos, respostas dinâmicas,
cartão de realização e ícones. O cronômetro deriva de timestamps persistidos e
âncora do servidor, recuperando realizações após recarregar. UUID de início e
rascunho de término ficam em sessionStorage por origem/usuário/criança/atividade;
retry de resposta incerta preserva payload. Recargas antigas não sobrescrevem
resultados recentes. Atualização automática ocorre a cada 15 segundos quando ocioso.
Dados de catálogo são compartilhados conforme permissões existentes, sem introduzir
isolamento por família que o projeto não oferece.

Evidências executadas e limitações estão em [tasks.md](tasks.md).
