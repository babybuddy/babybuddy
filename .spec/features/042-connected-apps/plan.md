# 042 — Technical Plan

Reference: [specification](spec.md).

## Proposed solution

Criar modelo `ConnectedApp` com FK para usuário, nome, identificador público,
hash da credencial, criação, último uso e revogação. Segredo aleatório gerado
somente em criação/substituição e retornado nessa resposta. Não registrar segredo
ou QR em logs, URLs, armazenamento persistente do navegador ou listagens.

Serviço de aplicação coordena criar, renomear, substituir e revogar, com
transações explícitas. Regras de validade ficam independentes do HTTP;
persistência usa ORM Django e geração/verificação de credenciais tem fronteira
testável. Handlers só autenticam, validam schemas, invocam casos de uso e
constroem respostas.

Adicionar router Ninja em `/api/v2/connected-apps/`, namespace `api-v2`, com
gerenciamento por sessão e CSRF. Adaptar autenticação DRF existente para aceitar
as novas credenciais sob `Authorization: Token`, preservando as antigas e
as verificações de conta. Não habilitar tokens globalmente na API v2: revisar
permissões por endpoint antes de expor qualquer operação a aplicativos.

Preservar formato do QR `BABYBUDDY-LOGIN:` com `url`, `api_key` e
`session_cookies`. Gerar localmente, sem serviço externo. Preservar subdiretórios,
HTTPS encaminhado e cookies específicos do ingresso; não incluir cookies de
sessão Django. Testar limitações de comprimento/formato de token nos consumidores.

Evoluir `CredentialPanel` para lista e criação de conexões, oferecendo nome,
cópia com feedback, seleção manual se clipboard falhar, QR e ocultação.
Substituição/revogação pedem confirmação simples que identifica a conexão.
Segredo e QR são descartados ao fechar a apresentação. Explicar que uma nova
substituição será necessária se a credencial não tiver sido guardada.

## Impacts

- Migração aditiva compatível com SQLite/PostgreSQL; preservar tabela DRF e tokens
  atuais. Não exibir painel legado nem inventar apps históricos na nova tela.
- Reutilizar catálogo de tradução, ícones e tokens visuais; sem mudança de tema.
- Preservar contratos `/api/` e fluxo antigo durante a transição. Não converter
  silenciosamente o botão legado de regeneração em revogação de todas as conexões.
- Sem alterações de container, implantação, dados de cuidado ou relatórios.

## Implementation sequence

1. Inspecionar tela clássica no navegador e consumidor do QR; registrar evidências.
2. Implementar modelo, migração, serviços e testes unitários.
3. Integrar autenticação e router; testar isolamento, CSRF e compatibilidade.
4. Implementar interface localizada e testes de comportamento.
5. Validar migrações, regressões e telas; atualizar documentação do QR e API.

## Validation strategy

Unidades reais com ORM/repositório, relógio, aleatoriedade e clipboard isolados.
Cobrir sucesso, falhas, concorrência de substituição/revogação, proprietário,
inatividade, expiração, último uso, hash, ausência de segredo nas listagens,
serialização do QR, URL e erros de cópia. Definir precisão do último uso sem
transformar cada request em escrita desnecessária.

Ampliar escopo da configuração unitária para todos os módulos Python novos e
linhas modificadas; medir frontend separadamente, ambos com mínimo de 95%.
Executar via `uv run coverage run --rcfile=.coveragerc.unit ...` e
`uv run coverage report --rcfile=.coveragerc.unit`; registrar comando completo e
suite efetiva após definição dos módulos. Executar testes frontend via `uv run
npm --prefix frontend ...` conforme scripts existentes. Não apresentar estes
comandos planejados como evidência de execução.

Integração separada: autenticação DRF, rotas Ninja, CSRF, permissões, migração
com tokens existentes em SQLite/PostgreSQL e leitura do QR em cliente real.
Browser: clássico antes da mudança; Nuxt claro/escuro, desktop/mobile, lista
vazia, criação, cópia, QR, cancelamento, substituição, revogação e erros.

## Risks and technical follow-ups

Hash impede recuperar o segredo depois de fechar a criação: comportamento
proposto precisa ficar claro na interface. Clientes podem impor restrições à
chave; verificar antes de escolher sua codificação. Revogação deve valer na
próxima autenticação sem depender de caches persistentes. O segredo copiado
entre aparelhos continua representando uma única conexão, sem identificação
automática confiável de instalações.

## Implemented contracts

- `ConnectedApp` registra a conexão, não um cadastro global de produtos.
- Token de 40 caracteres hexadecimais com 160 bits aleatórios; índice único do
  SHA-256 permite lookup sem armazenar o segredo. Nenhum JWT ou OAuth introduzido.
- Rotas de mutação usam POST, inclusive `/{app_id}/rename/`, conforme o transporte
  existente `Request` do frontend. As respostas tipadas omitem o hash.
- Último uso atualizado condicionalmente a cada cinco minutos. Revogação e
  substituição serializam escritas com transação e bloqueio da conexão.
- `CredentialPanel.vue` foi substituído pela nova experiência de conexões;
  `WorkspaceShell` fornece idioma e fuso ativos. Nenhum token global de tema mudou.
- A escolha adicional do usuário foi aplicada: o novo painel não exibe nem
  gerencia a chave compartilhada. Endpoints antigos não foram removidos como
  efeito colateral. Os clientes usam as novas credenciais na API de dados atual;
  gerenciamento de credenciais continua exclusivo da sessão web.
