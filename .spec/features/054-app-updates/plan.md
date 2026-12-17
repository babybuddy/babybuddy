# App Updates — Technical Plan

AppRelease em babybuddy, migração aditiva. Serviços em app_releases.py isolam
regras de views Ninja. Androguard lê metadados binários em arquivo temporário;
streaming limita memória do upload. Arquivo privado persistente e download via
sessão, sem redirecionar cookies a outra origem. Componente Nuxt no menu staff.
Android consulta versão/certificado nativos, baixa em cache privado, verifica hash,
pacote/versão/certificado e encaminha ao instalador. Permissão por origem com
retorno explícito para instalar. Builds/testes em diretório exclusivo do Jatobá.

Androguard 4.1.4 foi fixado após conferir a versão publicada e os ajustes do
parser em https://github.com/androguard/androguard/releases. Licença Apache-2.0:
https://github.com/androguard/androguard. Não introduzir SDK Android ou Java no
runtime distroless. A publicação bloqueia as linhas existentes em ordem estável
antes de verificar o histórico, evitando decisões concorrentes sobre versões.

Keep the global version check and lock order. Compare signing certificates
during update discovery instead of requiring the preceding upload's key.
