# Technical Plan

Helper de apresentação em reports.bmi_reference recebe figura e criança; utiliza
reports.growth.curves e tabelas locais, sem consultas ou mutações. Serviço existente
mantém autorização e séries. Nuxt inclui IMC no controle de referência existente.
Testes isolam leitura das tabelas e ORM; integração confere a API real e CSVs.
