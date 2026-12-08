# 023 — Incident Tracking

- Status: completed locally
- Created: 2026-11-30
- Updated: 2026-11-30
- Code reference: `344d70e6`, com alterações locais preexistentes.

Documentos: [plano técnico](plan.md) e [tarefas](tasks.md).

## Problem and objective

Permitir cadastrar situações e registrar quando ocorreram com uma criança.
Exemplo: selecionar Vômito em jato, informar o horário e salvar a ocorrência.

## Scope

Cadastro reutilizável de situações; ocorrência por criança com data/hora e
intensidade e observações opcionais; consulta, edição e exclusão com permissões existentes.
Catálogo inicial: Projectile vomiting (Vômito em jato), Bleeding (Sangramento),
Fever (Febre), Reflux (Refluxo), Severe cough (Tosse forte).
Sem diagnóstico, recomendação clínica ou registro automático de temperatura.

## Current behavior and sources

Inspecionados `core/models.py`, `core/forms.py`, `dashboard/workspace/catalog.py`,
`resources.py`, `form_projection.py`, `api_v2/workspace.py`, `dashboard/read_model.py`
e componentes Nuxt `WorkspaceShell`, `RecordEditor` e `ActivityIcon`.
Não existe fluxo clássico de intercorrências para migrar. Feature 022 trata
atividades personalizadas; intercorrências constituem cadastro próprio.

## Requirements

| ID    | Expected behavior                                                                     |
| ----- | ------------------------------------------------------------------------------------- |
| RF-01 | Cadastrar novas situações com nome obrigatório.                                       |
| RF-02 | Disponibilizar as cinco opções iniciais traduzidas, sem duplicá-las em upgrades.      |
| RF-03 | Registrar criança, situação, data/hora, intensidade opcional e observações opcionais. |
| RF-04 | Consultar e corrigir ocorrências, com filtro por criança.                             |
| RF-05 | Não apagar situações referenciadas; proteger histórico.                               |
| RF-06 | Exigir sessão, acesso ativo, permissões de modelo e acesso a crianças.                |
| RF-07 | Reutilizar componentes, temas e localização; escolhas diretas de situação.            |

## Acceptance criteria

- [x] Criar situação adicional e registrar múltiplas ocorrências por criança.
- [x] Confirmar opções iniciais em pt-BR e inglês e preservação após upgrade.
- [x] Validar campos obrigatórios, datas e permissões; proteger cadastros referenciados.
- [x] Validar interfaces no navegador e registrar telas e estados inspecionados.
- [x] Testes unitários com cobertura >=95% do código entregue; integração separada.

## Decisions and open questions

- Ocorrências são pontuais, sem cronômetro; horário editável, inicialmente agora.
- Intensidade confirmada pelo usuário: leve, moderada ou intensa; sem seleção automática, com opção Não informado.
- Cadastros compartilhados pela instalação, conforme modelo de acesso existente.

## Outcome

Implementado e validado localmente: situações, ocorrências, intensidade, histórico, permissões e traduções. Nenhuma publicação ou implantação realizada. Evidências e limites em tasks.md.
