# 026 — Bath and Diaper Care

Status: completed — Jatobá preview. Created: 2026-11-30.

Banho é um registro pontual da criança, com horário editável e somente observações
opcionais. Não usa cronômetro. Disponibilizar cadastro, histórico e último banho
com tempo decorrido na web e no Android.

Troca de fralda recebe uso de pomada para assadura, Sim/Não em escolhas diretas.
Novo formulário inicia em Não, sem toque obrigatório adicional. Dados anteriores e
clientes que não enviam o campo mantêm valor desconhecido, sem inventar histórico.

Critérios: CRUD autorizado por permissões Django e criança; horários futuros
rejeitados; datas/fusos localizados; histórico ordenado inclusive registro retroativo;
rascunhos preservados em falhas; nenhuma alteração nos timers existentes; compatibilidade
com servidor antigo; cobertura unitária >=95% do comportamento alterado e testes
integrados separados. Android compilado/testado exclusivamente em Docker/Jatobá.

## Outcome

Web/API e Android 0.7.0+13 entregues no ambiente LAN de testes. Dados existentes
preservados. Cobertura e verificações em tasks.md; instalação/teste no aparelho
físico permanece pendente. Não houve atualização do servidor k3s na porta 18766.
