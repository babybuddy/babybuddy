# 060 — Tasks

- [x] Confirmar configuração por criança no perfil e opção de restaurar padrão.
- [x] Inspecionar contratos existentes e referência matemática.
- [x] Salvar feature de permissões em branches separadas antes de iniciar.
- [x] Implementar domínio, modelo, migração, formulário e previsão.
- [x] Integrar apresentação web clássica/Nuxt e Android.
- [x] Unitários >=95%, integração, regressão e verificação visual web.
- [x] Registrar evidências, limitações e atualizar documentação.

## Branches

Permissões preservadas em `feature/child-access-and-social-login`: backend
`d0ef2957`; Android `2d3aaed`. Anotações anteriores estão nos stashes identificados.
Nova feature em `feature/diaper-brand-weight-limits`, a partir de `master` backend
e `main` Android. Nenhum push, deploy ou alteração de banco real nesta tarefa.
Alterações simultâneas de PDF e Diário de outras tarefas foram preservadas.

## Validation — 2026-12-07

Docker Jatobá, cópia isolada `/home/jairomr/builds/babybuddy-diaper-brand.qrvJMO/backend`.
Comandos abaixo executados dentro do container de teste com `uv run --no-sync`.

| Escopo                      | Comando / evidência                                                                                                                                                                                 | Resultado                                                                                            |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| Unidade                     | `coverage run --rcfile=.coveragerc.diaper-brand manage.py test core.tests.test_diaper_brand_unit core.tests.test_diaper_size_rash_unit --noinput`                                                   | 18 testes passaram                                                                                   |
| Cobertura                   | `coverage report --rcfile=.coveragerc.diaper-brand`                                                                                                                                                 | 145/145 linhas, 100% nos seis módulos medidos, incluindo migração; nenhuma exclusão adicional        |
| Adaptadores existentes      | Mesmos unitários com `--source=core,api_v2`, JSON cruzado com `git diff --unified=0`                                                                                                                | 7/7 linhas executáveis alteradas de `core.models`, `core.forms` e `api_v2.diaper_inventory` cobertas |
| Integração/regressão SQLite | `manage.py test core.tests.test_diaper_brand_integration core.tests.test_diaper_size_rash_integration core.tests.tests_forms --noinput`                                                             | 78 testes passaram; `collectstatic` necessário antes da suíte clássica                               |
| PostgreSQL 18               | `manage.py test core.tests.test_diaper_brand_integration --noinput` com DB_ENGINE/DB_HOST do container isolado                                                                                      | 2 testes passaram; banco de testes criado/removido                                                   |
| Upgrade SQLite              | `manage.py migrate --noinput` sobre banco sintético previamente migrado até 0062                                                                                                                    | 0063 aplicada; crianças existentes preservadas e perfil reaberto                                     |
| Migração                    | `manage.py makemigrations --check --dry-run`                                                                                                                                                        | Sem alterações pendentes                                                                             |
| Frontend                    | `npm test -- --coverage --coverage.include=app/components/workspace/DiaperBrandFields.vue --coverage.include=app/lib/diaperBrandFields.ts --coverage.include=app/components/workspace/DataForm.vue` | 252 testes; linhas 97,97% no escopo, módulos novos 100%, DataForm 97,80%                             |
| Frontend build/tipos        | `npm run build`, `npm run typecheck`                                                                                                                                                                | Aprovados                                                                                            |
| Estilo/tradução             | Black, djlint, Prettier dos arquivos da feature; `manage.py compilemessages -l pt_BR -l pt`                                                                                                         | Aprovados                                                                                            |

A medição de unidade não inclui os testes de integração. `.coveragerc.unit` foi
estendida com os novos módulos; isso não afirma cobertura global do repositório.
Logs separados no diretório isolado: `integration.log`, `postgres.log`,
`frontend-tests.log`, `frontend-build.log`, `native-tests.log`, `native-api.log`,
`native-build.log`. Evidência Android detalhada na feature 062 do outro repositório.

## Browser inspection

- Antes de alterar Nuxt: perfil clássico em `/children/preview-a/edit/`, com CSS,
  conferindo ordem, sexo por botões, datas, intervalos, imagem e ação Enviar.
- Depois: perfil clássico pt-BR com marca persistida e decimais com vírgula, mantendo
  os campos anteriores. Limites usam entrada textual decimal para evitar valores
  localizados inválidos em `input[type=number]` do HTML clássico.
- Nuxt: perfil em desktop (viewport padrão) e 390×844, claro/escuro; seleção de modo,
  marca, sete pares de limites, foco, mensagem de erro em português, estado de
  salvamento desabilitado e ações móveis. Nenhum token de tema compartilhado mudou.
- Gravação e reabertura confirmaram P máximo=8 na criança sintética A; máximo=3
  foi rejeitado quando mínimo=4,25. Escolher padrão e salvar ocultou a personalização
  ao reabrir; nova gravação personalizada também confirmada.
- Comparação entre crianças e efeito no cálculo cobertos pela integração real.
- Captura da configuração salva/reaberta: `/tmp/babybuddy-diaper-brand-profile.jpg`.
- Android: componentes e integração API testados; não houve aparelho conectado
  inspecionado. Build não comprova validação visual nativa nem publicação.

`git diff --check` passou com `core.whitespace=cr-at-eol`, preservando o CRLF
já existente em `core/models.py` e `core/forms.py`. Containers e túnel temporários
foram encerrados após as verificações; artefatos e logs isolados foram mantidos.

## Publication request — 2026-12-07

Usuário autorizou publicar e cadastrar Huggies Máxima Proteção. Publicação preparada
em worktree isolada, sem incluir PDF/Diário nem permissões/OAuth. Versão API 3.6.0;
Android 3.7.0+52. A instalação consultada tem uma criança, Maria Morgana.

Fonte comercial verificada: https://www.huggies.com.br/fraldas/huggies-fralda-descartavel-maxima-protecao
(consulta 07/12/2026): P 3,5–6; M 5,5–9,5; G 9–12,5; XG 12–15; XXG 14–20 kg.
RN e RN+ não constam na linha e serão registrados com limites abertos, sem atribuir
faixas de outra linha à Máxima Proteção. XXXG consta na fonte, mas está fora dos
sete tamanhos suportados e do escopo confirmado. A gravação no perfil será feita
após confirmação da implantação, preservando os demais dados da criança.

### Publication evidence

- Backend commit `fc9d1cf7dfba16df1727e77cd0cd8606b07c0cc7` enviado a
  `origin/master`; tag anotada `v3.6.0` enviada e destino confirmado por
  `git ls-remote`. Alterações concorrentes não foram incluídas.
- Docker no Jatobá: `uv sync --frozen`, compilação pt/pt_BR e
  `uv run npm exec -- gulp lint` aprovados; `uv run npm exec -- gulp coverage`
  aprovou 1.213 testes (5 ignorados) e 1 teste isolado adicional.
- **Implantação pendente:** em 07/12/2026, a página Actions do GitHub informa que
  os workflows deste fork foram suspensos por volume de uso e que um mantenedor
  precisa reativá-los. Nenhum run foi criado para esse commit/tag. A leitura da
  API de produção ainda não apresenta `diaper_brand` nem `diaper_limit_mode`.
- **Huggies ainda não gravada:** cadastro depende da implantação confirmada.
  Script preparado em `/tmp/configure-huggies.py`, com cópia prévia do perfil,
  preservação dos demais campos e verificação da referência usada pela previsão.
- Logs desta verificação no Jatobá:
  `/home/jairomr/builds/babybuddy-diaper-brand.qrvJMO/release-{lint,tests}.log`.
