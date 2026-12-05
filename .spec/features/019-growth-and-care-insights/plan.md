# 019 — Technical Plan

Regras de conversão e pareamento em reports.measurements, independentes de Django.
Apresentação em reports.insights; consultas e permissões em reports.services.
Referências OMS em CSV empacotado, leitura em reports.references, sem rede no runtime.
Modelos/formulários Django recebem campos aditivos; projeção compartilhada já suporta
metadados de unidade, sufixo localizado e horário. Ninja recebe parâmetros tipados de referência/agrupamento.
Nuxt reutiliza ReportChart, controles semânticos e tema existente.

Migração 0045 depende da 0044 criada em trabalho paralelo de breast-side tracking;
não altera nem reverte esse trabalho. Sem migração em banco de produção.

Validar conversões, ausência de unidades, permissões, múltiplas pesagens, IMC no mesmo
dia, divisão de durações e DST, alimentação sem quantidade e ordenação, referências.
Mocks nas fronteiras ORM/arquivo e testes de integração para persistência/HTTP.
Medir escopo novo integral e linhas alteradas dos arquivos compartilhados separadamente.

## Updated storage decision (user clarification)

As medidas persistem valor e `unit`: cm, kg ou K para registros novos, vazio para
legado sem escala informada. A migração de esquema não converte valores antigos.
Preferências por usuário (comprimento, peso, temperatura) controlam entrada/exibição;
a unidade é escolhida somente no perfil e aparece à direita do campo numérico.
O formulário transporta a unidade como metadado oculto e valida/converte no Django
antes de gravar, inclusive quando o perfil muda com um formulário já aberto. Serializers DRF preservam valores externos métricos/Celsius,
convertendo armazenamento de temperatura para K. Relatórios convertem medidas e
referências OMS para a mesma unidade de exibição; IMC continua kg/m².

`convert_measurement_units` oferece dry-run padrão, escala de origem configurável,
backup JSON exclusivo com permissão 0600, transação e bloqueio de linhas na aplicação.
Coluna unit torna a operação idempotente; linhas já canônicas não são reconvertidas.
Foi autorizado assumir cm/kg/°C para antigos, mas a conversão só será aplicada na
cópia isolada de validação. Não alterar banco real nem executar conversão ao iniciar.
