# 048 — Growth and Feeding Analysis

Status: published as 3.1.2; browser and connected-device verification pending. Created: 2026-12-04.

Site, Android e PDF devem explicar ganho/perda/estabilidade de peso e variação
de altura, além da perspectiva futura. Comparar a duração da última mamada no
peito com as 15 anteriores da mesma criança, conforme confirmação do usuário.

Usar duas últimas medidas válidas de datas distintas, unidades do perfil e
projeção linear a 30 dias da última medida. Exibir datas, variação absoluta,
percentual e ritmo diário. Projeção é extrapolação matemática, não meta clínica.
Não gerar valores não positivos; dados insuficientes devem ficar explícitos.
Mamadas concluídas ordenadas por término/ID; percentil empírico pelo posto médio
(anteriores menores + metade das iguais)/n. Mostrar n, intervalo histórico e
explicar que o percentil não indica adequação nutricional. Excluir futuro.
PDF consulta histórico até a data final, explicitando datas fora do período.
Permissões por recurso, API aditiva e snapshots anteriores compatíveis.

Aceite: cálculos compartilhados, tradução, testes unitários >=95%, integração,
web e PDF inspecionados; Android validado em Docker no Jatobá, fluxo real
registrado separadamente. Sem publicação implícita.

## Outcome

Cálculos e textos compartilhados entregues nos três destinos, com cobertura e
integração registradas em tasks.md. PDF sintético de duas páginas inspecionado;
APK release universal 3.1.2+34 publicado no Jatobá; servidor v3.1.2 implantado e verificado. Validação visual web e fluxo Android
conectado pendentes por indisponibilidade das superfícies nesta sessão.
