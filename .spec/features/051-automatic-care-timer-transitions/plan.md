# 051 — Technical Plan

Reference: [specification](spec.md).

## Proposed solution

Definir uma política de transição por tipo de atividade, independente de HTTP e
ORM. Um serviço de aplicação coordena autorização, identificação da criança,
validação, finalização da sessão anterior e início/registro do novo cuidado.
Views, formulários e handlers Ninja delegam a esse serviço; clientes não
implementam versões independentes da regra.

Persistência usa transações Django e proteção contra concorrência por criança,
com estratégia verificada tanto em SQLite quanto PostgreSQL. Não considerar
`select_for_update()` suficiente para SQLite. Eventos de atualização devem ser
emitidos após commit, mantendo o histórico e os clientes coerentes.

Adicionar identificação estruturada de atividade e dados necessários à conversão
somente após inspecionar os fluxos reais. Timers genéricos existentes continuam
válidos e não são classificados a partir de nomes. A finalização deve reutilizar
as validações de Sleep/Feeding, sem chamar apenas `Timer.stop()`.

### Optional simultaneous milk expression

Incluir na política a coexistência explícita de amamentação com extração na
outra mama. Reutilizar as regras de lado e volume da feature 018 e verificar
as fronteiras de unidades da feature 035, sem gravar volume extraído em
`Feeding.amount`. O método de extração (`passive`/`active`) é distinto do
método de alimentação. Não atribuir método presumido a registros antigos.

Planejar seção opcional no fluxo de amamentação, com escolhas diretas de lado
e método e campo identificado em mL. Quando não utilizada, não criar extração.
Preservar esses dados em rascunhos, erros, edição e finalização automática.
Definir vínculo com `Pumping` e gravação atômica sem duplicar o volume nos
relatórios; respeitar também as permissões de extração. Inspecionar contrato
de armazenamento antes de definir a conversão de mL, preservando clientes
legados e dados existentes. Não inferir duração da extração a partir da mamada.

## Impacts

- Possível migração aditiva para classificação/contexto da sessão, preservando dados.
- Novo contrato tipado em `/api/v2/`, composto em `api_v2/api.py`, com autenticação
  e permissões explícitas. Preservar contratos DRF e clientes antigos.
- Inspecionar web clássica, Nuxt e Android antes de definir integração e campos.
- Reutilizar componentes, ícones e mensagens traduzidas; preservar rascunhos,
  escolhas diretas e atalhos sem novas confirmações obrigatórias arbitrárias.
- Coordenar troca de fralda com a feature 050: estoque e registro devem manter
  sua consistência quando houver falha na transição.
- Histórico e relatórios recebem registros reais finalizados, sem estimar dados
  de alimentação ou criar durações de fralda.

## Implementation sequence

1. Resolver dúvidas da especificação e inspecionar fluxos no navegador e Android.
2. Mapear dados obrigatórios, sessões e rascunhos; definir contrato compatível.
3. Implementar política e serviço transacional, com testes unitários.
4. Integrar entradas web/API e clientes com testes de regressão e sincronização.
5. Validar banco, concorrência, permissões e apresentação; atualizar documentação.

## Validation strategy

Testar política real com relógio controlado e serviço com fakes/mocks nas
fronteiras de persistência e publicação. Cobrir transições, dados incompletos,
permissões, crianças distintas, duplicação, rollback e tempos inválidos.

Cobrir extração opcional ausente, métodos passivo/ativo, ambos os lados,
conversão exata de exemplos em mL dentro da precisão do armazenamento,
valores negativos/não finitos, edição, permissões e ausência de contagem
dupla. Verificar que extração simultânea não encerra amamentação, não altera
última mama amamentada e não é contabilizada como ingestão. A regra descreve
registro do cuidado, sem avaliação clínica ou estimativa de produção de leite.

Definir configuração de cobertura que inclua todos os módulos de produção novos
ou alterados, sem usar média global. Executar a suíte unitária com `uv run coverage
run --rcfile=<feature-config> -m django test <unit-suite>` e relatório com
`uv run coverage report --rcfile=<feature-config> --fail-under=95`; caminhos
concretos serão definidos quando os módulos forem implementados. Medir frontend
e Android separadamente e registrar comandos reais, escopo e percentuais.

Executar integrações SQLite/PostgreSQL separadas, incluindo ações simultâneas,
consumo de timer, estoque de fraldas e compatibilidade de rotas. Builds e testes
Android seguem o ambiente Docker/Jatobá. Comparar telas clássicas e Nuxt no
navegador, incluindo mobile e estados relevantes, antes de declarar paridade.

## Risks and technical follow-ups

Campos obrigatórios ainda ausentes podem impedir conversão automática; resolver
sem inventar valores. Timers de outro cuidador podem exigir permissão adicional.
Offline e timers legados sem tipo exigem decisão explícita. Não houve inspeção
visual nem validação de execução nesta etapa de planejamento.
