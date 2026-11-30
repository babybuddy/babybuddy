# Release Deploy Webhook — Tasks

- [x] Tags versão/latest e job dependente usando ambiente prod.
- [x] Secret referenciado, sem valor persistido no código.
- [x] Helper HTTPS com timeout, logs sem URL e bloqueio de redirects.
- [x] 5 testes unitários passando; cobertura 41/41 linhas (100%).
- [x] YAML validado e contratos needs/environment/tags conferidos.
- [ ] Confirmar build/push no GitHub Actions e resposta do webhook.
- [ ] Confirmar saúde da instalação após implantação.

Comandos: uv run coverage run --rcfile=.coveragerc.deploy -m unittest babybuddy.tests.test_release_deploy_unit;
uv run coverage report --rcfile=.coveragerc.deploy. HTTP e ambiente mockados,
sucesso, erro HTTP, erro de rede, timeout (OSError) e URL inválida exercitados.

Correção de diagnóstico em 30/11/2026:
- [x] Status visível para respostas não 2xx e HTTPError, incluindo redirects.
- [x] Categorias seguras para DNS, timeout, TLS/certificado e conexão.
- [x] Regressões verificam ausência do token nos logs, fechamento da resposta
  de erro e uma única chamada HTTP, com dependências mockadas.
- [x] Comandos de cobertura acima repetidos: 100% do helper, sem exclusões.
- [x] `uv run black --check babybuddy/release_deploy.py babybuddy/tests/test_release_deploy_unit.py`.

O log de CI fornecido contém apenas `deploy_webhook_request_failed`; não permite
determinar a causa original. Nenhum webhook real foi chamado nesta correção.
Após publicar o helper atualizado, a próxima execução poderá distinguir status
HTTP de problemas de transporte. Deploy e saúde continuam pendentes.
