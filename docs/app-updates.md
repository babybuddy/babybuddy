# App Updates

Administradores podem distribuir o APK Android pelo mesmo servidor usado pelo
aplicativo. Na plataforma, abra **Atualizações do aplicativo** no menu lateral.

1. Selecione o APK (até 200 MiB) e descreva as novidades.
2. Use **Enviar rascunho**. Confira a versão identificada no arquivo.
3. Use **Publicar** para oferecer essa versão aos aplicativos conectados.
4. **Retirar** impede novos downloads. Não desinstala nem reverte versões já
   instaladas; um download iniciado antes da retirada pode terminar.

O servidor lê o pacote, versionCode, versão e certificado do APK. O pacote deve
ser `org.babybuddy.preview.babybuddy_mobile`. Versões repetidas são rejeitadas;
a publicação exige versão mais recente e certificado igual ao histórico já
publicado. APKs com um assinante v2/v3 são suportados nesta etapa. A leitura do
certificado não representa verificação criptográfica completa no servidor:
a integridade do download e a identidade são conferidas no app, e o Android
verifica a assinatura integral antes de instalar.

No aplicativo, acesse **Configurações → Atualizações do aplicativo**. A consulta
ao abrir também informa quando existe atualização compatível. Toque em
**Baixar e instalar** e confirme no instalador do Android. Se o sistema solicitar
permissão para instalar a partir deste app, conceda-a e retorne à mesma tela.
A versão inicial que inclui este recurso precisa ser instalada manualmente;
versões anteriores não passam a ter o atualizador somente com a atualização da API.

## Operations

- Implantar o backend/frontend atualizado e executar as migrações Django antes
  de publicar APKs. A migração `babybuddy.0041_apprelease` é aditiva.
- Arquivos permanecem fora da mídia pública, em `app-releases` no diretório pai
  de `MEDIA_ROOT`. Incluir esse diretório e o banco nos backups.
- Upload e publicação exigem sessão staff e CSRF. Consulta e download exigem
  sessão autenticada. Não existe link público de APK nesta API.
- O servidor da conta determina a origem; subcaminhos são preservados e não há
  transporte de senha/cookies em URLs. Para uso pela internet, o servidor deve
  ser acessível pelo endereço HTTPS configurado no aplicativo.
- Se houver proxy externo com limite próprio de upload, ele deve comportar o
  APK e o envelope multipart. O limite da aplicação é independente dos anexos
  de notas. Esta feature não modifica o proxy externo nem a instalação da família.

Contratos: `GET /api/v2/app-updates/?version_code=…&certificate_sha256=…`,
`GET/POST /api/v2/app-releases/`,
`POST /api/v2/app-releases/{id}/status/` e
`GET /api/v2/app-releases/{id}/download/`.
