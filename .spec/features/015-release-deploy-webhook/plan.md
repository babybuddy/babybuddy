# Release Deploy Webhook — Plan

Workflow existente publica ambas as tags no mesmo build. Job deploy separado,
needs: image, environment: prod, acesso contents: read. Helper stdlib Python
executado via uv run --no-project; valida HTTPS e host, bloqueia redirecionamentos,
timeout de 30 segundos, falha para resposta não 2xx. Sem retry automático para
não duplicar deploy. Unidade HTTP mockada; secret só por variável de ambiente.
Não há mudanças Django/API/schema. Testar o helper com 95% mínimo de linhas.
