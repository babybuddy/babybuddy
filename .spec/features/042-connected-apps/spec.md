# 042 — Connected Apps

- Status: completed locally
- Created: 2026-12-01
- Updated: 2026-12-01
- Code reference: `feature/release-3.0.0`, `edcc091ede4f989e31bb47a723848c0c66adcf53`

Related documents: [technical plan](plan.md) and [tasks](tasks.md).

## Problem and objective

O token atual pertence ao usuário e é compartilhado pelos clientes. Substituí-lo
desconecta todos. Permitir vários aplicativos conectados por usuário, com uma
credencial independente por conexão e configuração por cópia ou QR code.

## Scope

Gerenciamento das conexões no Baby Buddy, autenticação da API e pareamento
compatível com clientes existentes. Criar um novo aplicativo móvel e implementar
OAuth não fazem parte desta proposta.

## Current behavior and sources

Inspeção de código, sem execução ou comparação visual nesta etapa:

- `babybuddy/models.py`: `Settings.api_key` usa o token DRF por usuário.
- `api/authentication.py`: autenticação também bloqueia acesso expirado.
- `babybuddy/templates/babybuddy/user_add_device.html`: chave, regeneração e QR.
- `babybuddy/templates/babybuddy/login_qr_code.txt` e `docs/login-qr-code.md`:
  prefixo `BABYBUDDY-LOGIN:` e JSON com `url`, `api_key`, `session_cookies`.
- `dashboard/workspace/accounts.py` e
  `frontend/app/components/workspace/CredentialPanel.vue`: o Nuxt também oferece
  chave e QR, ainda com credencial compartilhada.
- `api_v2/api.py`: Ninja usa sessão por padrão; tokens DRF não são herdados.

## Requirements

| ID    | Expected behavior                                                                             |
| ----- | --------------------------------------------------------------------------------------------- |
| RF-01 | Um usuário pode criar várias conexões nomeadas, cada uma com token próprio.                   |
| RF-02 | Ao criar a conexão, oferecer copiar token e ler QR code da mesma credencial.                  |
| RF-03 | Preservar prefixo e campos do QR existente, URL base e suporte ao ingresso Home Assistant.    |
| RF-04 | Listar conexões com nome, criação, último uso e situação; ausência de uso deve ser explícita. |
| RF-05 | Renomear, substituir token e revogar uma conexão sem afetar as demais.                        |
| RF-06 | Gerenciamento restrito ao proprietário autenticado por sessão, com CSRF nas mutações.         |
| RF-07 | Tokens respeitam permissões atuais, usuário inativo e expiração do acesso.                    |
| RF-08 | Preservar tokens e consumidores legados durante a transição, sem regeneração automática.      |
| RF-09 | Localizar textos, datas, estados e acessibilidade; reutilizar componentes e temas existentes. |

## Acceptance criteria

- [x] Duas conexões do mesmo usuário autenticam independentemente; revogar ou
      substituir uma não altera a outra.
- [x] Cópia e QR entregam a mesma credencial. Imagem decodificada com ZXing;
      formato confrontado com o parser Android. Pareamento por câmera em aparelho
      físico não executado; não se afirma validação completa do cliente móvel.
- [x] Outro usuário não lista nem altera a conexão, inclusive fornecendo seu ID.
- [x] Token inválido, revogado e de usuário inativo ou expirado é recusado.
- [x] Tokens existentes continuam aceitos e permissões não são ampliadas.
- [x] Erros de cópia, carregamento, lista vazia e confirmação são utilizáveis em
      desktop/mobile e temas claro/escuro.
- [x] Código novo/alterado tem ao menos 95% de cobertura de linhas exclusivamente
      unitária, incluindo arquivos não executados; integração medida separadamente.
- [x] Comandos via `uv run`, resultados e inspeções visuais registrados em tasks.md.

## Decisions and open questions

| Date       | Decision or open question                                         | Rationale / status                                                             |
| ---------- | ----------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| 2026-12-01 | Nova experiência sem painel legado                                | Orientação adicional do usuário; contratos antigos ficam fora da reformulação. |
| 2026-12-01 | Vários apps por usuário; copiar token ou ler QR                   | Confirmado pelo usuário.                                                       |
| 2026-12-01 | Uma conexão representa uma instalação/integração nomeada          | Implementado; permite distinguir dois aparelhos do mesmo app.                  |
| 2026-12-01 | Mostrar segredo e QR apenas na criação/substituição; guardar hash | Implementado após autorização; reexibição exige substituir o token.            |
| 2026-12-01 | Sem prazo novo obrigatório nem escopos adicionais nesta etapa     | Implementado; mantém as permissões e expiração da conta.                       |

## Outcome

Implementado e validado em ambientes descartáveis. Tela nova independente, sem
painel de chave compartilhada. Serviços, modelo e migração próprios; endpoints
Ninja de gerenciamento por sessão; tokens novos aceitos na API de dados existente.
Detalhes, comandos, resultados e limites em [tasks.md](tasks.md).

Não publicado nem implantado. Nenhum banco da família foi alterado.
