# 020 — Activity Card Recency

- Status: completed locally
- Created: 2026-11-30
- Code reference: 344d70e6, com alterações locais preexistentes preservadas.

## Problem and objective

Mostrar nos cards de alimentação, sono e fraldas quanto tempo passou desde a
última atividade, como no resumo Android. Preservar as contagens do dia selecionado.

## Requirements

- Tempo desde o início registrado, atualizado automaticamente a cada segundo,
  independente do dia selecionado e da preferência de ocultar registros antigos.
- Filtrar pela criança; na visão conjunta, mostrar a ocorrência mais recente.
- Consultar todo o histórico permitido, sem o limite de 500 registros da listagem.
- Desconsiderar horários futuros; ausência de registro recebe estado vazio explícito.
- Texto, plurais e data/hora no idioma e fuso ativos; manter estilos compartilhados.
- Preservar sessão, permissões e contratos existentes; resposta Ninja aditiva.
- Pelo menos 95% de cobertura unitária das mudanças, com relógio e ORM simulados.

## Sources

`CareOverview.vue`, `dashboard/read_model.py`, `api_v2/dashboard.py` e
Android `mobile/lib/features/summary/summary_panel.dart` / `summary_store.dart`.
É uma melhoria dos cards existentes, sem migração de formulário clássico.

## Outcome

Implementado e validado localmente; evidências em [tasks.md](tasks.md). Sem deploy ou alterações de dados persistidos.

## Child profile intervals — 2026-11-30

Extensão solicitada: reproduzir as cores do Android, com configuração persistida
no perfil da criança. Alimentação aceita intervalo opcional em minutos; fraldas
oferecem Desativado / Intervalo de tempo / Meta diária. Para a meta, o intervalo
é 1440 minutos dividido pelo número de trocas, sem arredondamento (8 = 180 min).
Campos opcionais, inteiros positivos; apenas uma modalidade de fraldas persistida.
Registros existentes permanecem sem limite definido. A configuração não é importada
do armazenamento local Android, nem muda o app Android nesta tarefa.

Cores: normal antes de 80%, atenção entre 80% e 100% inclusive, ultrapassado
acima de 100%. Sem registros ou sem limite, cor normal. Estado também expresso
em texto. A visão conjunta permanece neutra, evitando misturar limites de crianças.
Sono não recebe limite, em paridade com o Android. Meta diária orienta o intervalo,
não altera a contagem do dia e não é uma regra baseada na quantidade já registrada.

Status desta extensão: completed locally. Migração aditiva 0047 preparada; validação de formulário, restrições no banco, testes e inspeção visual concluídos. Aplicada apenas na cópia temporária de testes, sem deploy.
