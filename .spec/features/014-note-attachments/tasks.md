# Note Attachments — Tasks

- [x] Modelo/migration 0042 e armazenamento privado.
- [x] Serviço de validação/persistência e endpoints Ninja autenticados.
- [x] Componente reutilizável, traduções e integração no formulário.
- [x] Testes unitários >=95%, integração e verificação visual do componente.

## Evidências — 2026-11-30

Unidades backend: `uv run coverage run --rcfile=.coveragerc.note-attachments -m django test api_v2.tests.test_note_attachments_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit --settings=babybuddy.settings.test --noinput`, seguido de `uv run coverage report --rcfile=.coveragerc.note-attachments`.
36 testes passaram. Escopo: note_attachments (core e API), serviço attachments,
resources e workspace API. 398/399 linhas (99,75%); novos módulos 102/102 (100%).
ORM, storage e autorização isolados nos testes unitários.

Integração separada: `uv run manage.py test api_v2.tests.test_note_attachments_integration api_v2.tests.test_workspace_integration --settings=babybuddy.settings.test --noinput`.
14 testes passaram. Cobertura funcional: upload múltiplo, prévia, download,
permissões, associação à nota, imagem legada preservada, upload desabilitado,
falha de validação sem criar nota e limpeza após commit/exclusão.

Frontend: `uv run npm --prefix frontend run test:coverage` — 88 testes em 12
arquivos; linhas globais 99,31%, NoteAttachments 100%, DataForm 100%,
RecordEditor 98,48%. Testes exercitam seleção, prévia, remoção, desfazer,
limpeza de Object URLs e envio multipart pelo editor real.
`uv run npm --prefix frontend run typecheck` passou; aviso preexistente de Node 20
local fora da faixa suportada pelo Nuxt. Build publicado usa Node 24.
Catálogo pt_BR compilado com `uv run manage.py compilemessages -l pt_BR --ignore=.venv --settings=babybuddy.settings.test`.

Visual: componente real em prévia local com dados fictícios, 1280x720 e 390x844,
temas claro e escuro. Conferidos foto/documento, arquivo pendente, quebra de
nomes, remoção pendente e desfazer. Sem transbordamento observado. A comparação
clássica disponível na etapa anterior exigia login; a compatibilidade do campo
Note.image foi verificada por integração. Não houve validação ponta a ponta
no site público nem alteração de dados reais.

Implantação pendente: nenhuma migration executada em produção, imagem não
publicada nesta tarefa. Backup deve incluir banco, mídia legada e novo diretório
privado. A migration apenas adiciona tabela; não converte SQLite/PostgreSQL.
