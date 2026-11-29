# Projeto

## Objetivo

Baby Buddy é uma aplicação web para ajudar responsáveis e cuidadores a registrar
a rotina de bebês e consultar seu histórico. A interface reúne atividades,
medições, cronômetros, uma linha do tempo e relatórios.

## Funcionalidades identificadas

| Área | Recursos existentes | Referência local |
| --- | --- | --- |
| Crianças | Cadastro, nomes, nascimento, previsão de nascimento e foto | [Modelos](../core/models.py) |
| Rotina | Alimentação, sono, troca de fraldas, extração de leite e tempo de bruços | [Rotas](../core/urls.py) |
| Medições e cuidados | Peso, altura, perímetro cefálico, IMC, temperatura e medicação | [Modelos](../core/models.py) |
| Organização | Notas, etiquetas e cronômetros | [Rotas](../core/urls.py) |
| Acompanhamento | Painel, linha do tempo, gráficos e percentis de crescimento | [Dashboard](../dashboard/), [relatórios](../reports/), [views](../core/views.py) |
| Contas | Login, recuperação de senha, preferências e gestão de usuários | [Rotas da aplicação](../babybuddy/urls.py) |
| Integrações | API REST, dados de aplicações e webhooks | [API](../api/urls.py), [webhooks](../webhooks/) |
| Administração | Importação e exportação pelo Django admin | [Guia](../docs/import-export.md) |

## Usuários e acesso

O sistema possui contas padrão, contas de leitura e cuidadores, além do atributo
`staff` para acesso administrativo. As permissões efetivas dependem dos grupos,
das permissões individuais e dos atributos do usuário; esses nomes não representam
isolamento entre famílias ou crianças.

Na documentação atual, cuidadores podem acessar todas as crianças da instância.
O cadastro de uma criança não constitui uma organização ou um espaço privado
independente. Consulte as [regras de acesso](regras.md) antes de propor mudanças
nessa área.

## Experiência e localização

- Interface web com templates Django e componentes Bootstrap.
- Dashboard Nuxt/shadcn local com resumo, histórico, perfis e consulta de medicações;
  cadastros/edições ainda usam os formulários Django. Consulte o
  [guia local](../frontend/README.md).
- Traduções disponíveis, incluindo português brasileiro.
- Preferências de idioma e fuso horário por usuário.
- API para clientes e integrações externos.

Fontes: [README](../README.md), [preferências](../babybuddy/models.py),
[guia de usuários](../docs/user-guide/managing-users.md) e
[dependências de interface](../package.json).

## Definições pendentes para as melhorias

O frontend e a cópia local em SQLite foram implementados na
[Nuxt Dashboard and Local Sandbox](features/005-nuxt-dashboard-local-sandbox/spec.md).
Produção não recebeu alterações nesta entrega.

O [K3s Test Environment](features/006-k3s-test-environment/spec.md) executa agora
essa cópia no Jatobá, reduzindo o consumo no PC ao túnel de acesso. SQLite e mídia
persistem em volume exclusivo; não há sincronização automática com a VM.

O planejamento de medicações reúne [Medication Treatment Tracking](features/002-medication-treatment-tracking/spec.md)
e [Medication Calendar](features/004-medication-calendar/spec.md): cadastrar o remédio,
frequência, início/término e modo de administração, visualizar doses no calendário
e confirmar quando foram dadas. Horário previsto, horário real e instante do
registro permanecem distintos. Para essas features, a etapa autorizada continua
sendo especificação e planejamento, sem implementação.

[Countdown Activities](features/003-countdown-activities/spec.md) está implementada
em `babybuddy-test`: cadastros reutilizáveis, contagem regressiva e histórico com
notas. A infraestrutura Web Push está configurada; recebimento real no Android
com Chrome ainda exige validação no dispositivo. Não houve implantação em produção.

- Dispositivos e infraestrutura para os lembretes Web Push.
- Quem utilizará a instalação e quais restrições de acesso serão necessárias.
- Ambiente de execução, banco efetivo e processo de implantação.
- Integrações que precisam manter compatibilidade.
- Metas de desempenho e usabilidade, caso sejam relevantes para a melhoria.

Esses pontos são contexto ainda não informado, não requisitos já decididos.
