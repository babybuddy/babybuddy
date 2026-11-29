# Regras e limites existentes

Este é um levantamento inicial, não um catálogo exaustivo. Antes de alterar uma
regra, conferir seus pontos de validação e os testes do fluxo afetado.

## Datas e duração

Em [core/models.py](../core/models.py), os helpers `validate_date` e `validate_time`
rejeitam valores futuros quando chamados pelos modelos. `validate_duration` impede
fim anterior ao início e aplica limite padrão de 24 horas, comparando em UTC.
`validate_unique_period` verifica interseções com o conjunto de registros recebido.

Por exemplo, `Sleep.clean()` verifica início e fim, duração e sobreposição com
outros registros de sono da mesma criança. Outros modelos chamam combinações
diferentes de validações. Não assumir que todo registro aplica as mesmas regras,
nem que um `save()` direto executa automaticamente `clean()`.

## Cronômetros

`Timer` guarda o usuário responsável, o início e uma criança opcional.
`can_be_consumed_by()` permite consumir o próprio cronômetro ou aquele para o qual
o usuário possui `core.delete_timer`. A conversão em atividade remove o cronômetro.
Reiniciá-lo atualiza o início.

Fontes: [modelo](../core/models.py) e [guia de cuidadores](../docs/user-guide/managing-users.md).

## Acesso

- As permissões da API DRF existente mapeiam leitura, criação, edição e exclusão para permissões
  dos modelos Django. Conferir também regras específicas de cada endpoint.
- A API Ninja em `/api/v2/` usa sessão Django por padrão; novas features precisam
  definir autorização explicitamente. O endpoint de liveness é público.
- O grupo de cuidadores tem permissões limitadas por tipo de registro, mas não
  por criança. Permissões adicionais podem vir de outros grupos ou do usuário.
- Os registros de atividades não oferecem autoria geral por usuário; a relação
  do cronômetro com seu usuário não equivale a auditoria de todas as atividades.
- Contas podem ter prazo de acesso. O guia descreve bloqueio de acesso web e API
  depois do vencimento.
- Segundo o guia, salvar o formulário de usuário sem nenhum dos dois perfis
  restritos selecionados produz uma conta padrão com `superuser`. Remover o perfil
  de cuidador não é o procedimento de revogação de acesso; desativar a conta é.

Fontes: [permissões da API](../api/permissions.py),
[guia de usuários](../docs/user-guide/managing-users.md),
[formulários](../babybuddy/forms.py) e [middleware](../babybuddy/middleware.py).

## Webhooks

Eventos identificam tipo de mudança e ID do objeto; o consumidor consulta a API
para obter os detalhes. A entrega usa assinatura HMAC-SHA256 e admite repetições.
O consumidor deve tratar duplicatas; não há garantia de entrega única.

Os sinais não cobrem operações como `QuerySet.update()`. Uma melhoria que passe a
usar escrita em lote precisa avaliar seu efeito nas notificações.

Fontes: [sinais](../webhooks/signals.py) e [documentação](../docs/configuration/webhooks.md).

## Critérios a considerar em cada melhoria

Registrar os efeitos sobre dados existentes, permissões, interface, API,
fuso horário, traduções e integrações quando forem aplicáveis. Para alterações
de schema, explicar a migração e como preservar ou transformar os registros.
Para cada contrato alterado, indicar compatibilidade e validação esperada.

Esses são pontos de revisão para as próximas especificações, não resultados de
testes ou garantias adicionais sobre a implementação atual.
