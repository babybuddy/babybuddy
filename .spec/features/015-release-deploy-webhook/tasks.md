# Release Deploy Webhook — Tasks

- [x] Tags versão/latest e job dependente usando ambiente prod.
- [x] Secret referenciado, sem valor persistido no código.
- [x] Helper HTTPS com timeout, logs sem URL e bloqueio de redirects.
- [x] 3 testes unitários passando; cobertura 29/29 linhas (100%).
- [x] YAML validado e contratos needs/environment/tags conferidos.
- [ ] Confirmar build/push no GitHub Actions e resposta do webhook.
- [ ] Confirmar saúde da instalação após implantação.

Comandos: uv run coverage run --rcfile=.coveragerc.deploy -m unittest babybuddy.tests.test_release_deploy_unit;
uv run coverage report --rcfile=.coveragerc.deploy. HTTP e ambiente mockados,
sucesso, erro HTTP, erro de rede, timeout (OSError) e URL inválida exercitados.
