# Technical Plan

Regra pura em core/diaper_inventory.py. Projeção existente fornece histórico e
saldo. Contrato API preservado; Nuxt/Android consomem estimativa sem recalcular.
Sem migração nem alteração retroativa das trocas. Validar regra e integrações
com uv no Docker Jatobá. Implantação pública é evidência separada.
