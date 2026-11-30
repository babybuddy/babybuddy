# Stable Countdown Sync

Estado: implementação, validação remota em andamento.
Manter a tela de contagens montada durante atualização. Preservar relógio,
controles e edições; evitar consultas periódicas sobrepostas ou com página oculta.
Sincronização da amamentação é referência; não alterar seu fluxo.
Sem troca de transporte ou runtime: WSGI, Nginx e API permanecem.
