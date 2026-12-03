# 043 — Mobile App Pairing

- Status: implemented and validated; deployment pending
- Created: 2026-12-01

Complemento autorizado da feature042 para conectar o Flutter Android por QR ou
por endereço/token. O app utiliza sessões v2; a chave é trocada por uma sessão
vinculada à conexão, sem armazenar a chave original no dispositivo. Login por
senha permanece independente. Nenhuma publicação está implícita.

Critérios: sessão com CSRF; recusa a chave inválida/revogada/conta expirada;
revogar/substituir invalida todas as sessões daquela conexão na próxima chamada,
sem afetar outras; sessão derivada não gerencia credenciais/contas; contrato HTTP
real com app; cobertura unitária de código novo/alterado >=95%; testes em Docker
Jatobá. Respeitar subdiretórios e ingresso; sem credenciais em logs/URLs.
