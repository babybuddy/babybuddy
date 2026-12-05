# Technical Plan

Ampliar DoseAdministration com status given/skipped e Medication opcional,
constraint de coerência e unicidade existente por tratamento/horário. Migração
preserva administrações atuais como given. Caso de uso transacional compartilhado
com lock no tratamento, sem mudanças nas contagens de administrações.
Ninja POST treatments/{id}/skip; agenda com status, skipped_at e can_skip.
Android persiste chave de reenvio, filtra alertas/alarmes, exibe Não dada no card.
Web apenas apresenta o novo estado no componente existente.
Validar regras/permissões/conflitos/migração/contrato, cobertura unitária >=95%
do código backend alterado, widgets, prévias e APK no Docker Jatobá.
