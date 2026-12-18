# ChatGPT MCP Authorization

Status: published. OAuth discovery verified in production. Consent tested in isolation.

O ChatGPT precisa descobrir um servidor OAuth ao receber HTTP 401, cadastrar um cliente e solicitar consentimento antes de consultar registros. Preservar tokens da feature 063. Manter dados familiares protegidos durante a descoberta. Validar ambas as grafias do endpoint, limites de acesso, renovação e revogação.

Referências: [autenticação do ChatGPT](https://developers.openai.com/plugins/build/auth), [plano](plan.md), [verificações](tasks.md).
