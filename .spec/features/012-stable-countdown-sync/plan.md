# Implementation Plan

CountdownWorkspace preserva cards por ID e ignora poll enquanto já carrega ou
edita. WorkspaceShell mantém conteúdo em refresh da mesma identidade. useResource
oferece preservação opt-in; mudança de identidade limpa os dados como antes.
Erro de recarga exibe mensagem sem desmontar o conteúdo preservado.

Testes com respostas atrasadas e identidade de componentes; cobertura >=95% no
código modificado. Build Nuxt, typecheck e testes via uv em Docker Jatobá.
Não alterar estilos nem sequência de ações, não escrever no servidor da família.
