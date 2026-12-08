# System Release — Tasks

- [x] Confirmar inclusão de todas as alterações atuais dos dois projetos.
- [x] Inspecionar versões, fluxos de publicação e contratos upstream.
- [x] Incluir audit no contexto e runtime Docker; versão backend 3.1.0.
- [x] Concluir testes backend/frontend/Flutter/nativos e upgrade sintético.
- [x] Commit e push nos dois projetos; conferir SHAs remotos.
- [ ] Publicar tags e acompanhar workflows.
- [ ] Verificar imagem, implantação e arquivos da Release.

Validação da câmera/launcher em aparelho físico continua separada da publicação.

## Validation — 2026-12-03

- `DATABASE_URL=sqlite:///:memory: uv run manage.py test --settings=babybuddy.settings.test --noinput`: 1.068 testes, OK, um ignorado. Primeira execução identificou CareChangeRevision na regra de cobertura de webhooks; o teste agora exclui explicitamente metadados internos, e a suíte completa foi repetida com sucesso.
- `uv run npm --prefix frontend run test`: 231 testes aprovados; `run typecheck` aprovado.
- Hook `uv run npm exec -- gulp lint`: Black, djlint, Prettier e estilos aprovados. Saída gerada de MkDocs excluída dos formatadores, mantendo fontes verificados.
- Docker Jatobá: imagem release 3.1.0 compilada; migrações sobre SQLite sintético da imagem anterior preservaram criança e `.secretkey`. Auditoria instalada, runtime sem `/bin/sh`, Nginx respondeu 200 e sessão anunciou `care_events_supported: true`.
- Docker Jatobá, Flutter 3.38.3: format/analyze aprovados, 227 testes aprovados e 54 condicionais ignorados; Gradle 26 testes nativos sem falhas. `flutter build apk --release` aprovado.
- APK 3.1.0+32 universal: certificado anterior preservado, SDK mínimo29. SHA256 `2a222ba085ec4d4f4be3ec51ec9603042680aa9b88085bdf2d78fc60bad6fa2c`; download LAN respondeu200: http://192.168.10.1:18765/Baby-Buddy-3.1.0.apk.
- Logs locais em `output/release-3.1.0/` e `../babybuddy-for-android/artifacts/release-3.1.0/`.

## Publication

Push confirmado: backend `bd361bc9124ea6db824ea3464cb1145c3e811245` em
`feature/release-3.0.0`; mobile `2fa776fa73497d32cb38f99170c81c118f6241c2`
em `feature/multiplatform-releases`.
Tag servidor v3.1.0 aponta para o commit validado; workflow Container Release
47131585697 iniciado. O push móvel iniciou Flutter Releases 47130499675.
Assinatura Android no CI depende do secret ANDROID_KEYSTORE_BASE64 ausente;
usuário foi orientado a configurar a chave existente, sem gerar nova identidade.

Antes do deploy: site respondeu200, buildId `bebb8f64-6044-44c9-8192-0b523e05ac21`,
sem `care_events_supported`. Não confundir tag enviada com implantação saudável.

### Server published

Em 03/12/2026, jobs image/deploy do run47131585697 concluíram com sucesso.
Imagem `ghcr.io/jairomr/babybuddy:3.1.0` e `latest`, digest
`sha256:da70db70bea7bf2869370f23dafc2fbd3a32c175ec210269bc6960a7e2d06d7a`.
Site https://babybuddy.gcl.app.br/ respondeu200 com buildId
`37577529-7f20-4e45-ac5d-9ebe82a12ac3`. A sessão pública respondeu200 com
`care_events_supported: true`; GET no novo endpoint session/connect retornou405,
confirmando a rota POST montada. Nenhum cuidado real foi criado para essa verificação.

Tag móvel v3.1.0 confirmada no mesmo commit2fa776f; workflow47131841498 iniciado.
Build Windows do push passou e o artifact15736700184 contém
`Baby-Buddy-3.1.0-Windows-Setup.exe` e ZIP portátil. Publicação conjunta dos
instaladores ainda aguarda os demais jobs. A pedido do usuário, validação visual
Windows continua na feature móvel042, branch `feature/windows-screen-validation`.
