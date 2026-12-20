# 065 — Recurring Activities

- Status: implemented locally (web and API), visual review pending
- Created: 2026-12-20
- Updated: 2026-12-20
- Code reference: c0f600c2

[Technical plan](plan.md) · [Tasks](tasks.md) · [Custom Activities](../022-custom-activities/spec.md)

## Objective

Programar uma atividade reutilizável em dias da semana selecionados, com horário local. A recorrência ficou fora do primeiro incremento da feature 022.

## Weekly workflow

1. Na ficha de Exercícios, escolher a criança e ativar a repetição semanal.
2. Marcar os dias em botões independentes e informar 08h00. Após salvar, conferir o resumo e a próxima data no catálogo.
3. No catálogo, abrir a ocorrência prevista e iniciar a atividade com um toque. Finalizar pelo fluxo existente. Guardar separadamente horário previsto e horários reais.
4. Pular somente a ocorrência de hoje ou pausar a série. Alterações futuras preservam o histórico. O registro avulso continua disponível.

## Acceptance criteria

- Segunda e sexta às 08h00 geram duas ocorrências por semana. Segunda a sexta gera cinco. A seleção explícita distingue os casos.
- Exigir pelo menos um dia e uma hora válida. Usar o fuso da agenda mesmo quando o cuidador estiver em outro fuso.
- Se o início ocorrer às 08h15, a próxima previsão continua às 08h00. Sem início, nenhuma realização ou duração entra nos relatórios.
- Dois cuidadores iniciando a mesma ocorrência recebem a mesma realização. Pular uma segunda mantém a sexta.
- Sem agenda, o fluxo atual permanece inalterado.

## Open questions

Escopo confirmado para atividades personalizadas. Uma regra por criança e atividade, com um horário comum aos dias marcados. Notificações e outros clientes ficam fora deste incremento.
