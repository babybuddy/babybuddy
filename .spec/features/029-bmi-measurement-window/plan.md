# 029 — Technical Plan

[Specification](spec.md)

## Responsibilities and dependencies

`reports.measurements` contém regras puras: normalização, índices por criança/data,
seleção da medida mais próxima e projeção ordenada. Não importa Django ou ORM.
`reports.bmi_estimates` verifica acesso e busca fontes com margem de cinco dias;
filtra a saída ao período pedido. Gráficos existentes reutilizam o cálculo puro;
API de estimativas e PDF reutilizam o serviço autorizado.

## Contracts

Preservar retorno `[(at, value)]` e API `[{at, value}]`, kg/m² e IMC manual.
Nenhuma migração, escrita nas medidas, mudança de frontend, tema ou rota.
View nesta entrega significa projeção calculada na aplicação, sem objeto SQL.

## Validation

Unidades, datas, crianças, empate, limites, ausência de medidas e recálculo com
objetos determinísticos; mocks apenas nos limites ORM/permissões. Integração separada
em SQLite descartável verifica leitura, isolamento, período e ausência de gravações.
