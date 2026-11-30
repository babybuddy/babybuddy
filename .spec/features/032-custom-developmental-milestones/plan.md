# 032 — Technical Plan

Reference: [specification](spec.md).

## Proposed solution

`core.DevelopmentalMilestone` armazena UUID, nome, descrição, intervalo decimal em
meses e fonte opcional. Migration 0052 cria a tabela e constraint de intervalo.
O identificador de observação é `custom_<uuid>`; não colide com códigos institucionais.
A definição é global à instância, seguindo o modelo de acesso atual do projeto.

`core/milestones/custom.py` implementa ModelForm e casos de uso de criação/leitura.
A projeção converte definições em `Milestone`, reutilizando integralmente o domínio
puro de calendário e estados da feature 031. Descrições e links são adicionados
na apresentação. Templates Vue escapam dados; URLs aceitam somente HTTP(S).

O caso de uso de criação valida o formulário e, se Visto antes estiver ativo,
verifica criança, permissão de marcar e data com a mesma regra das observações
existentes. `transaction.atomic()` envolve definição + observação: falha em
qualquer escrita desfaz ambas. Não há chamadas externas.

GET `/api/v2/milestones/definitions/form/` retorna o formulário projetado pelo
mecanismo existente. POST `/api/v2/milestones/definitions/` usa schema tipado,
recusa extras e devolve o código. Ambos exigem conta ativa e permissões;
POST exige CSRF e sessão. Nenhum contrato DRF muda.

`MilestoneEditor.vue` reutiliza DataForm, ToggleChoice, AsyncState, useMutation e
useResource. O seletor de criança é o do cabeçalho. O campo de data aparece no
slot do formulário ao selecionar Visto antes e participa da validação nativa.
A lista abre uma entrada de data por vez para observações anteriores; salvar
recarrega o contexto atual sem mudar o dia de consulta.

## Permissions

- Criar: `view_child`, `view_milestoneachievement`, `view_developmentalmilestone`
  e `add_developmentalmilestone`, todas em core.
- Consultar definições personalizadas: `view_developmentalmilestone`, além das
  permissões de acompanhamento já exigidas na página.
- Visto antes: também exige permissões add/change de MilestoneAchievement.
- Capability `can_create_milestones` no workspace controla o botão; backend
  verifica as mesmas permissões no acesso direto. Sem ampliação automática de grupos.

## Impacts

Nova tabela com suporte aos backends Django existentes; migrations aditivas.
Novos endpoints e campos opcionais/compatíveis (`description`, capability).
Nenhum runtime, configuração de container, dado familiar ou token de tema alterado.

## Implementation sequence

1. Modelo, constraint, formulário e catálogo combinado.
2. Criação autorizada/atômica com observação anterior opcional.
3. Schemas, endpoints, capability e tela.
4. Ação Visto antes na lista e traduções.
5. Unidades, integração, build, navegador e documentação.

## Validation strategy

Unidades testam o formulário real, regras e projeção. Mocks isolam ORM, consultas
de constraints, relógio e transação; a validação de constraints é exercitada de
verdade na integração. Rede é mockada nos componentes; testes cobrem formulário,
erros, cancelamento, idioma, criação, data anterior e roteamento.

Cobertura inclui todo `core.milestones`, modelo, migrations 0051/0052 e endpoint;
frontend inclui página e editor. Integração SQLite separada confirma constraint,
CRUD de observação, atomicidade/rollback, CSRF e permissões. Testar telas em
navegador isolado com conteúdo fictício e conferir estados visuais reais.

## Limitations

Sem edição/exclusão do catálogo, importação ou tradução automática de conteúdo
cadastrado. Uma definição fora da janela atual não aparece até ser pertinente
ou estar vencida sem observação. Idades continuam cronológicas como na feature 031.
