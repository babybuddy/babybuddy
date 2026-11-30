# 009 — Nuxt Workspace Migration

- Estado: em implementação.
- Criada em: 2026-11-29.

Referências: [plano](plan.md), [tarefas](tasks.md), [navegação](../008-sidebar-navigation/spec.md).

## Escopo confirmado

Migrar os fluxos da interface de usuário para Nuxt, exceto relatórios: medidas, atividades,
medicação existente, timers, histórico, crianças, etiquetas, conta, senha,
preferências, chave API/dispositivo, recuperação de senha, configurações do site,
administração de usuários (inclusive desbloqueio).
Remover dependência de links para formulários clássicos nos fluxos migrados. Preservar regras atuais,
permissões, validações, fotos, anexos, etiquetas e dados. A medicação passa a integrar a evolução de tratamentos e calendário das features
002/004, conforme autorização adicional do usuário. Countdown Activities (003)
continua planejada separadamente.

## Aceite

- Navegação na ordem da 008; conta/administração em área auxiliar,
  sem deslocar a ordem principal aprovada.
- CRUD completo em componentes compartilhados, estados de erro por campo,
  confirmação explícita de exclusão, paginação e busca sem truncar o histórico.
- Timers podem iniciar, editar, reiniciar e converter em atividades com a mesma
  autorização e transação do sistema existente.
- Relatórios ficam para uma entrega posterior, conforme ajuste explícito do usuário.
  Preservar suas rotas e interface existentes; não migrar seus gráficos nesta etapa.
  Isso não adia os gráficos de rotina da feature 007 nem o calendário de medicação.
- Todos os textos traduzidos pelos catálogos Django; idioma/fuso da sessão.
- Temas consistentes em todas as telas e estados, desktop/celular.
- APIs Ninja v2 com sessão/CSRF, testes de permissões e cobertura unitária >=95%.
- Validar no k3s de testes, preservar PVC e dados reais; produção não é alterada.

## Ajuste de escopo

Em 29/11/2026, o usuário retirou relatórios da migração atual. Conta,
configurações e usuários continuam incluídos; medicação evolui com 002/004.

## Classic interaction parity

A migração deve preservar o esforço de uso das telas clássicas, além de seus
campos e validações. Comparar no navegador antes de alterar cada fluxo.

- Alimentação: foto da criança, tipos e métodos como opções visíveis de um toque.
- Mamadeira: criança, tipo, início e quantidade, nessa ordem; sem método/fim extras.
- Fralda: grupo Conteúdo com botões independentes Molhado/Sólido; opções de cor
  visíveis, sem botão vazio e com todas as traduções.
- Sono: Soneca como botão selecionável, mantendo a semântica booleana.
- Notas: texto e anexo no corpo do formulário; etiquetas diretamente acessíveis.
- Campos avançados e etiquetas recentes preservados, incluindo preferência de
  expansão. Data/hora abre o seletor ao clicar no campo inteiro.
- No desktop, formulários ocupam a largura disponível da área principal, com
  margens consistentes e sem limites de card/conteúdo que deixem espaço lateral vazio.
- Salvar permanece acessível no celular; controles e cartões não podem ultrapassar
  a largura da tela ou esconder opções.
- Visão geral mantém Adicionar e início rápido de timer. Etiquetas são auxiliares,
  não atividades. Timers mantêm contador, autor e conversões diretas.
- Ícones próprios compartilhados: fralda, extração, sono e tempo de bruços, sem
  substituir conceitos distintos pelo mesmo ícone genérico.
- Exclusão comum tem Excluir/Cancelar. Digitação do nome fica restrita à criança,
  conforme o fluxo clássico; nenhuma confirmação adicional para timer.

## Complete Tag Quick Selection

Os botões de etiquetas dos formulários devem mostrar todas as etiquetas disponíveis,
ordenadas por uso recente. Não limitar a cinco botões nem truncar o catálogo em 256
sugestões. Etiquetas selecionadas aparecem no grupo removível e voltam às opções
quando removidas. Preservar cores, tradução, controles desabilitados e quebra de linha.
