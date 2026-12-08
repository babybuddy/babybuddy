# 040 — BMI WHO Reference

Status: completed locally. Created: 2026-12-01.

Corrigir relatório web de IMC sem curvas OMS: manter séries manuais/calculadas,
acrescentar P3/P15/P50/P85/P97 com tabelas oficiais já incluídas no projeto.
Reutilizar seleção automática pelo perfil, desligado, meninos e meninas.
Sem alterar medições, permissões ou janela de cálculo de cinco dias.
Não extrapolar referências fora da idade disponível. Respeitar idade corrigida.
Aceite: regressões, cobertura >=95%, build e inspeção visual do relatório.

A interface preserva os controles existentes: usar perfil ou desligar. Meninos e
meninas seguem a seleção do perfil; parâmetros explícitos continuam disponíveis
na API. Medidas e PDF já reutilizavam as curvas; esta correção atende ao relatório.
