# 005 — Plano técnico

## Arquitetura

`frontend/`: Nuxt 4, Tailwind 4 e shadcn-vue, com componentes selecionados do template
MIT e créditos preservados. Nuxt encaminha API/mídia exclusivamente ao Django local.
Sem acesso direto à VM pelo navegador. Usar Node 24 e npm, invocados via uv.

API Ninja em `api_v2/`: sessão/CSRF e projeção somente leitura de crianças/atividades.
Queries e autorização ficam em serviço separado do handler. Strings em inglês
traduzidas pelo Django e entregues ao Nuxt; pt-BR somente nos catálogos.

`babybuddy/settings/sandbox.py`: SQLite e mídia locais explícitos, cache em memória,
email local e webhooks sem destinos importados. Não reutilizar configuração S3,
autenticação de proxy ou credenciais de produção. Escutar somente loopback.

Importação: snapshot JSON e arquivos baixados da origem autorizada via GET, sem
seguir redirecionamentos autenticados para outros hosts. Exportação imutável antes
da escrita; reconstrução ORM atômica em banco vazio, com IDs, relacionamentos,
tags e datas preservados. Usuário local independente; não copiar contas/tokens.

## Validação

Unitários de importação e transporte com rede/filesystem/persistência mockados,
API com requests/clientes leves, queries com ORM mockado. Medir também configurações
e comandos novos. Integração separada para restauração, transação, login/CSRF e
permissões. Frontend: Vitest/Vue Test Utils, mocks apenas nas fronteiras HTTP/Nuxt,
cobertura de todos os arquivos de aplicação e componentes incluídos no build.
Build Nuxt e verificação visual em navegador após dados locais disponíveis.

Não migrar todo o tooling legado nem implementar as features 002/003/004 nesta entrega.
