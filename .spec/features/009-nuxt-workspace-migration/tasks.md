# 009 — Tasks

Referências: [spec](spec.md), [plano](plan.md).

- [x] Confirmar escopo incluindo conta e usuários, com relatórios adiados.
- [x] Inventariar rotas, formulários e políticas existentes.
- [x] Implementar contratos Ninja, serviços e permissões de recursos e conta.
- [x] Implementar CRUD, anexos, etiquetas, timers e histórico paginado no Nuxt.
- [x] Implementar configurações, usuários e telas de recuperação de senha.
- [x] Integrar lateral 008, catálogos Django e tokens de tema compartilhados.
- [x] Restaurar controles diretos, agrupamento, ordem e atalhos clássicos.
- [x] Testes unitários >=95%, integração, typecheck e build remoto.
- [ ] Concluir revisão de todos os fluxos, temas, idiomas e estados no navegador.
- [ ] Evoluir medicação para tratamentos/calendário conforme 002/004.

## Verificação automatizada — 29/11/2026

Backend: **55 testes unitários**, **841/841 linhas (100%)** no escopo de
`.coveragerc.unit`: API v2, serviços de workspace, read models de dashboard/gráficos,
snapshot local e settings de testes. Todos os arquivos medidos têm 100%.
Mocks nas fronteiras ORM/rede/relógio; integração não entra nessa medição.

```bash
uv run --no-project --with-requirements requirements.txt --with coverage python -m coverage run --rcfile=.coveragerc.unit manage.py test api_v2.tests.test_unit api_v2.tests.test_dashboard_unit api_v2.tests.test_activity_charts_unit api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit babybuddy.tests.test_local_snapshot_unit babybuddy.tests.test_k3s_settings_unit --settings=babybuddy.settings.test --verbosity=0
uv run --no-project --with coverage coverage report --rcfile=.coveragerc.unit
uv run --no-project --with coverage coverage json --rcfile=.coveragerc.unit -o data/k3s-test/workspace-unit-coverage.json
uv run --no-project --with-requirements requirements.txt python manage.py test api_v2 --settings=babybuddy.settings.test --verbosity=0
```

A última chamada passou **69 testes da API**, incluindo integração/rotas e unidades.
Verificou CRUD, upload, permissões, CSRF, consumo atômico/autor de timers,
confirmação restrita a crianças, agrupamento de fralda, traduções e ordem da mamadeira.
Esse total não é uma segunda medição de cobertura unitária.

Frontend: **64 testes unitários**, **914/919 linhas (99,45%)**, incluindo todos os
`.ts`/`.vue` de `app` e `nuxt.config.ts`, também arquivos não executados. Nenhum
arquivo com linhas executáveis ficou abaixo de 95%. `DataForm`, `ToggleChoice`,
projeção de campos e composables de timer cobertos. Build estático e typecheck passam.

```bash
docker --context jatoba-docker build --target frontend-check -f deploy/k3s/Dockerfile -t babybuddy-frontend-check:009-parity5 .
```

Esse target executa no servidor `uv run --no-project npm exec -- nuxt generate`,
`uv run --no-project npm run test:coverage` e `uv run --no-project npm run typecheck`.
Logs/relatórios locais ignorados pelo Git: `data/k3s-test/workspace-unit*`,
`workspace-api-regression.log`, `workspace-frontend-check.log` e
`workspace-frontend-coverage.json`. Aviso de depreciação de `css.devSourcemap`
no Nuxt, sem falha de compilação.

## Comparação com a interface clássica

Telas abertas no navegador antes desta revisão final: alimentação, mamadeira,
fralda, sono, medicação, extração, tempo de bruços, notas e peso. Fonte adicional:
`core/forms.py`, widgets, templates e navegação clássica. Comparações verificadas:

| Fluxo | Comportamento preservado/corrigido |
| --- | --- |
| Alimentação | Foto da criança, tipos/métodos visíveis, início/fim, etiquetas recentes |
| Mamadeira | Criança → tipo → início → quantidade; sem campos de método/fim |
| Fralda | Conteúdo agrupado; Molhado e Sólido independentes; oito cores sem opção vazia |
| Sono | Soneca como botão selecionável; início/fim e campos avançados |
| Extração / tempo de bruços | Início/fim, quantidade/meta; ícones distintos |
| Medicação existente | Administração, próxima dose, nome, dose e unidades visíveis |
| Notas | Texto/anexo no formulário principal e etiquetas acessíveis |
| Peso | Criança, valor e data; campos avançados |
| Timers | Contador sincronizado, autor, quatro conversões, reinício e exclusão simples |
| Visão geral | Adicionar, mamadeira ao lado de alimentação, início rápido; cuidados antes de medidas |

Componentes compartilhados: `ChoiceButtons`, `ToggleChoice`, `DateTimeField`,
`TagPicker`, `DataForm`, `ActivityIcon`, `QuickAddMenu` e `TimerClock`.
`AGENTS.md` agora exige inspeção da tela clássica no navegador, não somente leitura
dos campos, e comparação explícita de ícones/interações.

## Revisão visual desta rodada

- Fralda desktop e celular **390 × 844**, claro/escuro: sem overflow horizontal,
  seleção simultânea dos dois conteúdos, cores traduzidas e seleção visível.
- Data: clique no corpo do campo abriu o seletor nativo (árvore de acessibilidade).
- Campos avançados: expansão, preferência mantida entre formulários e adição de
  etiqueta recente sem salvar registros durante a inspeção.
- Alimentação móvel: tipos e métodos como botões, seleção de seio esquerdo,
  campos avançados e Salvar fixo acessível; desktop também inspecionado antes.
- Timer móvel: ícones de leite, gota, lua e sorriso; contador, quatro conversões
  e Excluir/Cancelar sem digitar nome. Confirmação cancelada, registro preservado.
- Menu Adicionar: revisão móvel encontrou recorte à esquerda; corrigido por
  posicionamento relativo à barra, com cuidados frequentes primeiro.
- Capturas locais em `data/k3s-test/visual-workspace/`. Essas inspeções não equivalem
  à aprovação visual de todas as telas, temas, estados e idiomas do sistema.

## Limites ainda abertos

A migração permanece **em implementação**. Filtros/colunas específicos de todas
as listas clássicas ainda precisam de auditoria completa; o histórico tem busca,
criança, tipo e etiqueta. Entrega real de e-mail de recuperação não foi validada
no ambiente de testes. Tratamentos/calendário (002/004), countdowns (003) e revisão
visual dos gráficos conforme referência (007) não são declarados concluídos por
esta entrega. Relatórios foram explicitamente adiados.

## Final test deployment and preservation

Atualização final no namespace `babybuddy-test`, com dry-run de servidor e
rollout concluídos; pod `babybuddy-ddfcb9b98-cxjps` pronto 2/2 e HTTP local 200.
Backend `20261129-009-parity3`, frontend `20261129-009-parity5`; digests fixados em
`deploy/k3s/kustomization.yaml`. Sem publicação Git nem alteração na VM de produção.

Backup online SQLite e mídia antes do rollout em `data/k3s-test/parity3-backup`.
Comparação posterior em `workspace-preservation.json`: as 19 tabelas `core_*`
preservam todas as linhas do backup anterior e da cópia original; nenhuma linha
original ausente/alterada, e hashes da mídia preservados. Registros novos feitos
pelo usuário nos testes permanecem, incluindo um timer e uma troca de fralda.
A revisão visual não salvou nem excluiu registros.

Correção final de largura: removidos limites de 1.100 px do card e 1.440 px do
contêiner de formulários. No navegador a 1920 × 920, card com 1600 px, margens
laterais de 36 px na área principal; em 390 × 844, card com 343 px e sem overflow
horizontal. Verificado claro/escuro. Captura: `diaper-desktop-full-width.jpg`.
Menu Adicionar final em 390 px: bordas x=16 e x=336, sem recorte, com fralda,
alimentação e mamadeira no início. Captura: `quick-add-mobile-final.jpg`.
Viewport temporário restaurado e servidor auxiliar de inspeção encerrado.


### Calendar, medication workspace and child selector

A página Medicações passa a abrir a agenda, com Novo tratamento e Histórico,
preservando o histórico antigo sem oferecer o cadastro avulso como fluxo principal.
Foto/nome/nascimento movidos da Visão geral ao seletor compartilhado; perfil
continua acessível. A ordenação da lateral incorpora Calendário após Visão geral.
Testes/inspeção desta rodada estão em [004/tasks.md](../004-medication-calendar/tasks.md).

## Complete Tag Quick Selection — 2026-11-30

Removidos os cortes de cinco botões no TagPicker e 256 sugestões na projeção do
formulário. O componente compartilhado mantém seleção, remoção, cores e o layout
flex-wrap existente. Nenhum texto novo foi introduzido.

Regressões: 12 etiquetas no frontend, seleção da última, restauração das opções e
estado desabilitado; 300 etiquetas no backend sem truncamento.

- `uv run coverage run --rcfile=.coveragerc.tags -m django test api_v2.tests.test_workspace_unit api_v2.tests.test_workspace_parity_unit --settings=babybuddy.settings.test --noinput`
- `uv run coverage report --rcfile=.coveragerc.tags`: 28 testes passaram; form_projection.py 87/87 linhas (100%), medição isolada sem dados de execuções anteriores.
- `uv run npm --prefix frontend run test:coverage -- tests/workspaceParity.test.ts --coverage.include=app/components/workspace/TagPicker.vue`: 18 testes passaram; TagPicker.vue 23/23 linhas (100%), branches 20/20 (100%).
- `uv run npm --prefix frontend run typecheck`: passou; ambiente local emitiu aviso sobre Node 20 fora da faixa suportada pelo Nuxt.

Comparação visual tentada em https://babybuddy.gcl.app.br/feedings/add/: redirecionou
para login. Screenshot anterior fornecido pelo usuário mostra os atalhos de etiquetas;
o código clássico confirma cinco atalhos e 256 sugestões. A mudança atual remove
explicitamente esses limites por solicitação do usuário. Validação visual autenticada
e implantação desta correção não realizadas neste turno.

## README showcase — 2026-11-30

- README atualizado com nova interface Nuxt, funcionalidades implementadas,
  imagem de exemplo do editor de notas e prévias reais de widgets do app Flutter.
- Dados fictícios somente; imagens clássicas mantidas em seção identificada.
- Guia frontend alinhado com funcionalidades atuais e comandos uv run.
- Validação documental: imagens inspecionadas, destinos relativos conferidos,
  git diff --check. Sem alteração executável; testes unitários não se aplicam.
