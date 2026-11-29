# Especificações do Baby Buddy

Esta pasta reúne o contexto do projeto e as especificações das melhorias. O objetivo
é manter requisitos, decisões e critérios de aceite junto do código, para orientar
o desenvolvimento e facilitar a retomada do trabalho.

## Base inicial

- Levantamento em **29/11/2026**, na branch `master`.
- Commit de referência: `1638cfb02e2681c5a0c2f24fdf8d20048fda995a`.
- A base descreve o código e a documentação local consultados. A aplicação, os
  testes e o ambiente de implantação não foram executados neste levantamento.
- A evolução posterior está registrada no [índice de features](features/README.md).
  Propostas devem ser identificadas como propostas, sem serem apresentadas como
  funcionalidades existentes.

## Índice

| Documento | Conteúdo |
| --- | --- |
| [Projeto](projeto.md) | Objetivo, funcionalidades e limites atuais |
| [Arquitetura](arquitetura.md) | Tecnologias, módulos, dados e integrações |
| [Regras existentes](regras.md) | Comportamentos relevantes para futuras alterações |
| [Desenvolvimento](desenvolvimento.md) | Referências de execução e validação |
| [Features](features/README.md) | Funcionalidades planejadas, organizadas em subpastas |
| [Modelo de feature](features/_template/spec.md) | Requisitos e critérios de aceite |

## Como usar

1. Consultar esta base e conferir o código relacionado antes de especificar uma mudança.
2. Copiar `features/_template/` para `features/NNN-english-feature-name/`, começando por `001`.
3. Registrar o problema, o resultado esperado, o escopo e critérios de aceite
   verificáveis. Marcar dúvidas como pendentes, sem inventar decisões.
4. Incluir a feature no índice de `features/README.md` e atualizar seu estado em
   `spec.md` conforme o trabalho evolui. Usar `plan.md` para a solução técnica e
   `tasks.md` para acompanhar a execução.
5. Durante a implementação, registrar decisões relevantes e os resultados das verificações.
6. Ao concluir, atualizar a base afetada e a documentação de uso em `docs/`, quando aplicável.

Estados sugeridos: `rascunho`, `especificada`, `em implementação`, `concluída` e
`cancelada`. Uma especificação concluída mantém o histórico; alterações posteriores
podem referenciá-la em outra melhoria.

As especificações podem ser escritas em português brasileiro, mas os nomes das
features (títulos e pastas) e o código-fonte devem estar em inglês. Seguir os padrões
do Django e os princípios de arquitetura limpa conforme o [AGENTS.md](../AGENTS.md).
`docs/` continua sendo a documentação de uso e
configuração. Em caso de divergência, registrar o comportamento observado e o
comportamento desejado separadamente, com suas fontes.
