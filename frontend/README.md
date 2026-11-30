# Nuxt Dashboard and Local Sandbox

O ambiente de testes agora também está disponível no
[k3s do Jatobá](../deploy/k3s/README.md), preservando os endereços locais por túnel.
Esse é o caminho recomendado neste computador; os comandos abaixo continuam
disponíveis para execução inteiramente local quando necessário.

Interface local em Nuxt 4, Tailwind 4 e shadcn-vue: resumo diário, gráficos de rotina,
histórico paginado, cuidados, medidas, tratamentos e doses, timers, crianças,
etiquetas, conta e administração de usuários. Cadastros e edições usam componentes
Nuxt reutilizáveis e APIs Ninja de sessão; preservam validações dos ModelForms Django.
Tratamentos, calendário de doses/eventos e contagens regressivas reutilizáveis
estão disponíveis nas features 002/003/004. Os 23 relatórios agora também estão
na interface Nuxt, organizados por assunto (feature 017). Notas aceitam múltiplos anexos, com limite de 10 MB
por arquivo e 90 MB por envio.
A auditoria completa de paridade segue em andamento na feature 009.

## Ambiente preparado

O snapshot da VM foi obtido em 29/11/2026, apenas por GET. Foram conferidos 1 perfil,
74 atividades, 13 etiquetas e a foto. Contas, tokens e configurações da VM não
foram importados. O usuário de testes é `local`; o administrador padrão foi
desativado. Os dados abaixo estão ignorados pelo Git:

- Banco ativo: `data/local-sandbox/babybuddy.sqlite3`.
- Foto local: `data/local-sandbox/media/children/1.jpg`.
- Exportação: `data/local-sandbox/exports/20261129T170839Z/snapshot.json` e `media/`.
- Conferência: `data/local-sandbox/exports/20261129T170839Z/verification.json`.
- Backup SQLite conferido: `data/local-sandbox/exports/20261129T170839Z/verified-local.sqlite3`.

Esta é uma cópia pontual. Registros posteriores na VM não entram automaticamente
no ambiente local. Alterações locais não são enviadas à VM.

## Executar

Na raiz do repositório, iniciar o backend:

```bash
uv run manage.py runserver 127.0.0.1:8001 --settings=babybuddy.settings.sandbox
```

Em outro terminal, dentro de `frontend/`:

```bash
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm ci
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run dev
```

Abrir [dashboard](http://127.0.0.1:3000/) ou
[interface clássica](http://127.0.0.1:8001/). Usar `127.0.0.1` nas duas interfaces
para compartilhar a sessão. O frontend exige Node 22 ou superior; os comandos
acima usam Node 24 sem substituir a versão do sistema.

Para definir outra senha do usuário **local**, na raiz do repositório:

```bash
uv run manage.py changepassword local --settings=babybuddy.settings.sandbox
```

Não usar `sandbox` em produção. Essa configuração fixa SQLite, armazenamento em
disco, cache em memória e email local, independentemente de `DATABASE_URL`/S3.
O proxy de desenvolvimento aponta para o backend local; no k3s, Nginx encaminha
a API para o backend do mesmo pod. Os formulários migrados usam rotas internas Nuxt.
Autenticação usa sessão Django e CSRF; nenhum token da VM é necessário para executar.

## Restaurar em um sandbox vazio

Preservar o banco ativo e a mídia antes de preparar outra base. O comando recusa
destinos fora do SQLite fixo e bases que já contenham registros de rotina.
Não utilizar opções que apaguem a base para contornar essa proteção.

Na raiz do repositório, com o destino vazio:

```bash
uv run manage.py migrate --settings=babybuddy.settings.sandbox
uv run manage.py createsuperuser --username local --settings=babybuddy.settings.sandbox
```

Copiar os arquivos de `media/` da exportação para `data/local-sandbox/media/`,
mantendo os caminhos relativos. Em seguida:

```bash
uv run manage.py restore_local_snapshot data/local-sandbox/exports/20261129T170839Z/snapshot.json --user local --settings=babybuddy.settings.sandbox
```

A importação valida os hashes da mídia e grava relacionamentos/etiquetas em uma
transação. IDs e datas são preservados; timers, quando presentes, recebem o dono
local. O snapshot bruto permanece disponível para conferência independente.

## Verificações

Dentro de `frontend/`:

```bash
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run test:coverage
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run typecheck
uv run npm exec --yes --package=node@24 --package=npm@11 -- npm run build
```

O relatório unitário inclui todos os módulos e componentes de `app/` e
`nuxt.config.ts`, inclusive os não executados. CSS é verificado por build e
inspeção visual. O limite de linhas é 95%, sem usar testes de integração.
Comandos Python e resultados completos estão nas
[tarefas da feature](../.spec/features/005-nuxt-dashboard-local-sandbox/tasks.md).

## Origem e limites

Adaptado de [Nuxt Shadcn Dashboard](https://github.com/dianprata/nuxt-shadcn-dashboard),
referência `54988681e50feaa4935828882da93faff06cf042`. Componentes Button, Badge e
Card preservam a [licença MIT original](LICENSE.template). O layout e a integração
foram adaptados para os dados reais do Baby Buddy, sem os serviços/demos do template.

O dashboard recebe até 500 registros por categoria permitida. Quando houver mais,
exibe aviso para consultar o histórico completo na interface clássica; resumos e
buscas nesse caso consideram apenas os registros carregados. O controle de acesso
continua por modelo, como no Baby Buddy; não há permissões novas por criança.
O frontend é uma SPA servida pelo Nginx no k3s de testes, acessível pelo túnel local.

## Activity Timelines

Selecionar um bebê e uma data no dashboard. Os gráficos diário, semanal, radial e
de distribuição usam o endpoint de período completo, sem o limite de 500 registros
do histórico. O calendário semanal começa na segunda; as setas mudam sete dias.
As cores são recebidas da API e compartilhadas pelos quatro gráficos.

Barras e arcos mostram intervalos; marcadores mostram registros pontuais.
Sobreposições recebem faixas próprias nas timelines e uma única categoria na
rosca. Medições sem horário ficam numa lista separada. Timers ativos aparecem
como timers, sem inferir o tipo pelo nome, e os dados atualizam a cada minuto.
Mouse, foco por teclado ou toque abrem os detalhes.

Os cálculos usam o fuso da sessão Django, recortam na meia-noite e preservam a
duração real em dias de 23/25 horas; esses dias apresentam aviso e, quando
necessário, escala de horários própria na linha semanal.
O seletor de tema suporta claro, escuro e preferência do sistema.

### Composição reutilizável

- `app/lib/activityCharts.ts`: projeção temporal, faixas sem ocultação, distribuição
  sem duplicação e geometria SVG; sem Vue ou HTTP.
- `useActivityCharts`: carregamento, atualização e descarte de respostas antigas.
- `DailyTimeline`, `WeeklyTimeline`, `RadialTimeline`, `TimeDistribution`: componentes
  independentes que recebem dados por props.
- `TimelinePlot`, `ChartFrame`, `ChartTooltip`, `ChartLegend` e `DateNavigation`:
  apresentação compartilhada.
- `ActivityIcon` (incluindo fralda) e `ThemeToggle`: reutilizáveis no restante da UI.
- `ActivityCharts`: conecta os componentes à API; `CareDashboard` apenas compõe a tela.

As próximas telas devem aproveitar essa base para a migração completa ao Nuxt.
Formulários ainda não migrados continuam abrindo a interface Django de testes.
Especificação e evidências: [Activity Timelines](../.spec/features/007-activity-timelines/spec.md).

A validação atual e seus limites estão em [Nuxt Workspace Migration](../.spec/features/009-nuxt-workspace-migration/tasks.md).

## Reports

A seção Relatórios reúne alimentação, sono, fraldas, crescimento e outros cuidados.
Selecione uma criança e um relatório. Os períodos de 7/30/90 dias terminam no
registro mais recente; Todos os registros restaura o histórico completo. Os atalhos
alteram a janela do gráfico; a tabela identificada como Todos os registros mantém
os dados completos. Distribuições sem eixo de data não exibem atalhos de período.

As séries podem ser ocultadas por botões acessíveis por teclado. O gráfico permite
zoom e exportação PNG; a tabela oferece uma alternativa textual. Curvas OMS são
pontilhadas, com as medições em linha contínua. O idioma e o fuso vêm da sessão;
as cores dos relatórios acompanham o tema, sem alterar os tokens das outras telas.
Plotly Cartesian e os idiomas são carregados sob demanda ao abrir um gráfico.

A API Ninja `/api/v2/reports/` lista apenas os relatórios permitidos;
`/api/v2/reports/{report_id}/?child_id=...` entrega dados e layout estruturados.
Nenhum HTML ou JavaScript do servidor é executado pelo frontend. A interface
clássica continua disponível. Foram corrigidos os intervalos de alimentação
(alinhados ao registro posterior) e totais de sono (meia-noite e horário de verão).

Para validar contra outro backend local, configure `BABYBUDDY_API_ORIGIN` ao
iniciar o Nuxt. O padrão permanece `http://127.0.0.1:8001`.
Evidências e cobertura: [Nuxt Reports](../.spec/features/017-nuxt-reports/tasks.md).

Os cards de alimentação, sono e fraldas mostram também o tempo desde o início da
última atividade registrada, com atualização automática e data/hora no fuso ativo.
Esse indicador considera todo o histórico permitido da criança, independentemente
do dia escolhido para as contagens (feature 020).

No perfil da criança, configure o intervalo de alimentação e escolha, para fraldas,
um intervalo em minutos ou uma meta diária. O intervalo da meta é 24 horas dividido
pelo número de trocas: 8 trocas/dia = 3 horas. O indicador fica normal antes de 80%,
amarelo de 80% até o limite e vermelho após o limite. Desativar mantém a cor normal.
As cores por intervalo se aplicam à criança selecionada, não à visão conjunta.
