# 022 — Custom Activities

- Status: in progress — web catalog/start/finish implementados localmente; Android e demais incrementos pendentes
- Created: 2026-11-30
- Updated: 2026-11-30
- Priority: not defined
- Code reference: `344d70e6`, com alterações locais preexistentes

Documentos: [plano técnico](plan.md) e [tarefas](tasks.md).

## Delivered web increment — 2026-11-30

Disponível no workspace Nuxt em `#/custom-activities`: categorias e áreas próprias,
atividades reutilizáveis com ficha, campos personalizados, início, recuperação de
realizações abertas e finalização com notas, respostas e duração calculada.
Histórico próprio paginado por criança; filtros do catálogo por nome, categoria,
área e arquivamento. Publicação de alterações cria revisão histórica independente.
Categorias, áreas e atividades começam vazias e podem ser cadastradas na interface.

API real com sessão, CSRF, permissões Django, controle de versão e repetição
idempotente. Não há integração com tokens DRF por herança. O frontend oferece
texto, texto longo, número, sim/não e escolha; não oferece configuração de limites
numéricos/unidades. A duração sugerida não altera a duração registrada.

Ainda pendentes: Android/APK, registro manual retroativo, edição/exclusão de
realizações concluídas, histórico geral/recência, filtros etários/de período,
exportação/importação/webhooks, PostgreSQL e upgrade com volume existente.
Nenhuma publicação ou migração no banco familiar foi executada.

## Problem and objective

Cadastrar atividades sem alterar código a cada nova necessidade. O usuário solicitou
nome, horário, duração opcional e campos próprios, com tipos inicialmente exemplificados como Brincadeira,
Exercício e Descanso; o usuário depois pediu repensar essa organização por completo. O usuário autorizou ampliar o plano e iniciar a implementação, incluindo Android.

Exemplo: categoria **Montar e criar** → atividade **Brincar com blocos** → ocorrência
para uma criança hoje às 15h, durante 20 minutos, com notas. A atividade pode definir
campos próprios como **Local** (texto) e **Participação** (escolha).

## Scope

- Cadastro de tipos e atividades; editor visual de campos por atividade.
- Registro, edição, exclusão e histórico por criança no Nuxt.
- Integração ao histórico geral e tempo desde a última ocorrência por atividade.
- API Ninja, permissões, localização, acessibilidade e preservação de dados.
- Incluído: Android Flutter com Start → Finalizar e salvar, reutilização do cadastro,
  recuperação após reabrir o aplicativo e registro manual de início/término.
- Fora da primeira implementação: lembretes, recorrência, anexos, fórmulas,
  campos condicionais e relatórios avançados.
- Banho e refluxo dedicados ficam fora deste plano. Será possível cadastrá-los como
  atividades, sem alegar atendimento a todas as funcionalidades específicas.
- Descanso não cria registros de sono nem altera seus totais. Atividades nativas
  continuam independentes.

## Current behavior and sources

Inspeção de código, sem execução ou comparação visual nesta etapa:

- `core/models.py`: atividades nativas com modelos próprios vinculados a `Child`.
- `dashboard/workspace/catalog.py` e `resources.py`: catálogo explícito, permissões,
  formulários Django e operações transacionais. Categorias de tags não são tipos de atividade.
- `dashboard/workspace/form_projection.py`: projeção de campos para o Nuxt.
- `dashboard/read_model.py` e `core/timeline.py`: fontes do histórico.
- `dashboard/activity_recency.py`: recência de alimentação, sono e fraldas, sem
  descoberta automática de atividades personalizadas.
- `api_v2/api.py`: sessão Django e composição Ninja sob `/api/v2/`.
- Features 009, 013 e 020: componentes reutilizáveis, categorias e recência.
- Motivação: [issue #217](https://github.com/babybuddy/babybuddy/issues/217).
  A solução abaixo é uma proposta local, não uma implementação upstream.

## Requirements

| ID    | Expected behavior                                                                                                                                  |
| ----- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| RF-01 | Criar, renomear e arquivar tipos; os exemplos não constituem uma lista fechada.                                                                    |
| RF-02 | Cadastrar atividade com nome, um tipo obrigatório, descrição opcional e ícone do catálogo compartilhado.                                           |
| RF-03 | Configurar campos por atividade: identificador estável, rótulo, formato, ordem e obrigatoriedade.                                                  |
| RF-04 | Registrar criança, atividade, data/hora, duração opcional, notas opcionais e valores dos campos próprios.                                          |
| RF-05 | Consultar histórico por criança, tipo, atividade e período, com edição/exclusão autorizadas.                                                       |
| RF-06 | Mostrar última ocorrência e tempo decorrido por atividade/criança, independente da paginação.                                                      |
| RF-07 | Arquivar cadastros sem apagar histórico e impedir exclusão de cadastros referenciados.                                                             |
| RF-08 | Preservar significado e formulário de ocorrências antigas após alterações de cadastro.                                                             |
| RF-09 | Aplicar autenticação e permissões distintas para tipos, atividades e ocorrências.                                                                  |
| RF-10 | Reutilizar componentes/temas, traduzir textos do sistema e respeitar idioma/fuso ativos.                                                           |
| RF-11 | Oferecer catálogo pesquisável com ficha da atividade: objetivo descritivo, materiais, passo a passo, cuidados, referência e faixa etária opcional. |
| RF-12 | Classificar uma atividade em zero ou mais áreas de desenvolvimento, independentemente do tipo.                                                     |
| RF-13 | Abrir a ficha e registrar sua realização para a criança, distinguindo duração sugerida da duração realmente registrada.                            |

### Activity library — reference supplied by the user

Em 2026-11-30 o usuário indicou o artigo
[Conheça 18 atividades para bebês, Kinedu](https://www.kinedu.com/pt/blog/atividades-para-bebes)
como referência. O artigo organiza sugestões por desenvolvimento físico, cognitivo,
linguístico e socioafetivo e apresenta explicações de realização. A interpretação para
o produto é um catálogo de atividades com instruções e registro de realização.

Proposta de organização:

- **Categoria de atividade:** experiência principal, conforme proposta abaixo; editável pelo usuário.
  “Categoria” é o nome apresentado na interface; `ActivityType` permanece o nome técnico.
- **Áreas de desenvolvimento:** classificação complementar, múltipla e opcional;
  cadastro próprio com nome, descrição, ícone e arquivamento; proposta inicial abaixo.
  Os nomes são uma adaptação de produto, não reprodução de uma taxonomia clínica.
- **Ficha:** nome, descrição/objetivo, materiais, passos ordenados, cuidados,
  link de referência, faixa etária opcional em meses e duração sugerida opcional.
- **Campos próprios:** perguntas configuradas para o registro, como material usado
  ou observações sobre participação; instruções da ficha não precisam virar perguntas.
- **Realização:** criança, horário, duração real opcional, respostas e notas.

Exemplo ilustrativo, sem prescrição de idade: **Leitura compartilhada**, tipo
**Histórias e conversas**, áreas **Linguagem/comunicação** e **Socioafetiva**. A ficha explica
a proposta e os materiais; ao registrar, o responsável informa quando aconteceu e
pode anotar o livro utilizado. Não preencher automaticamente duração real com a sugerida.

A primeira versão permite cadastrar e consultar essas fichas. Um catálogo inicial
pronto depende de definição de conteúdo e revisão: não importar textos, imagens ou
vídeos do Kinedu automaticamente. Referências externas são links, sem incorporação
automática de conteúdo. O artigo orienta a estrutura do produto, não valida segurança
ou adequação etária das atividades cadastradas.

Filtro por faixa etária é opcional e explícito, sem esconder o restante do catálogo.
Faixa não preenchida aparece como “não informada”; nenhuma idade é inventada.
Não inferir atrasos, pontuação de desenvolvimento, marcos atingidos ou recomendações
clínicas a partir de registros, idade ou frequência. Personalização automática fica
fora da primeira versão.

### Proposed activity categories

Proposta revisada após o usuário esclarecer que os três tipos iniciais eram apenas
ideias espontâneas. Organizar pela experiência que o responsável procura, usando
**Categorias de atividade** na interface. Não apresentar esta classificação como
uma taxonomia clínica ou escala de desenvolvimento.

| Categoria                 | Nome de origem para tradução | O que procurar aqui                                               |
| ------------------------- | ---------------------------- | ----------------------------------------------------------------- |
| Movimento e exploração    | Movement and exploration     | Brincadeiras com movimento, alcançar objetos e explorar o espaço. |
| Descobertas sensoriais    | Sensory discovery            | Explorar texturas, cores e características de materiais.          |
| Música e ritmo            | Music and rhythm             | Cantigas, palmas e brincadeiras com sons.                         |
| Histórias e conversas     | Stories and conversations    | Livros, histórias, nomeação de figuras e troca de sons/palavras.  |
| Montar e criar            | Building and creating        | Blocos, encaixes, desenho e outras criações.                      |
| Imaginação e faz de conta | Imagination and pretend play | Personagens, bonecos e representação de situações cotidianas.     |
| Passeios e natureza       | Outings and nature           | Passeios e observação do ambiente ao ar livre.                    |
| Afeto e tranquilidade     | Connection and calm          | Colo, interação tranquila e momentos de acolhimento.              |

São exemplos de organização do catálogo, não indicação de que toda atividade é
apropriada para toda idade. A ficha individual mantém contexto e orientações próprios.

Cada atividade tem uma categoria principal, escolhida por quem cadastra, e zero ou
mais áreas de desenvolvimento. A categoria responde **“o que vamos fazer?”**; as
áreas descrevem os aspectos associados à proposta, sem comprovar benefícios ou resultados.
Não duplicar a atividade quando ela envolver várias experiências: escolher a predominante.
Por exemplo, uma cantiga com gestos fica em Música e ritmo; um passeio para observar
árvores fica em Passeios e natureza. Uma atividade de texturas realizada no parque pode
ficar em Descobertas sensoriais, pois o local não determina a classificação.

Brincadeira é abrangente demais para separar o catálogo, e muitas das experiências
acima são brincadeiras. Sono, banho, alimentação e outros cuidados mantêm seus fluxos
próprios; Afeto e tranquilidade não registra sono automaticamente. Categorias de tags
continuam independentes; o título completo da tela evita confundir os dois cadastros.

Propor essas oito categorias como conjunto inicial editável, com nomes de origem em
inglês e tradução pt-BR. Conteúdo digitado pelo usuário não é traduzido automaticamente.
Usuário pode criar, renomear e arquivar categorias. Não criar a categoria genérica
“Outros” automaticamente; permitir novo cadastro quando nenhuma categoria servir.
A escolha final e o preenchimento inicial ainda são decisões de planejamento, não
migrações autorizadas nem implementação concluída.

### Proposed registration rules

As regras abaixo são propostas, ainda não confirmadas individualmente.

- Cadastros compartilhados pela instalação, reutilizáveis entre crianças; cada
  ocorrência pertence obrigatoriamente a uma criança.
- Nome de tipo único sem diferença de caixa/espaços externos; nome de atividade
  único dentro do tipo. Identidade por ID estável, nunca pelo nome exibido.
- Campos iniciais: texto curto, texto longo, número decimal, sim/não e escolha única.
  Número pode ter unidade descritiva e limites; nenhuma conversão automática implícita.
- Opções possuem IDs estáveis. Limites propostos: 20 campos por atividade, 30 opções
  por campo. Definir limites de texto/payload antes da implementação.
- Zero e falso são valores válidos, distintos de ausência. Sim/não obrigatório exige
  resposta explícita. Rejeitar campos desconhecidos e opções inválidas no servidor.
- Realização em andamento tem início e término nulo. Ao finalizar, salvar término e
  calcular duração exata a partir dos instantes, sem arredondar para minutos. Finalização
  imediata pode ter duração zero; rejeitar término anterior ao início ou no futuro.
- Registro manual aceita início e término; registro pontual sem término/duração precisa
  de estado explícito para não ser confundido com cronômetro em andamento e fica pendente
  de contrato. Duração sugerida da ficha não preenche a duração realizada.
- Horário sugerido é agora, editável; rejeitar início futuro. Sobreposição é permitida.
  Consultas por data respeitam o fuso ativo.
- Alterar nome, tipo ou campos da atividade cria uma revisão imutável. Novos registros
  usam a revisão atual; antigos preservam nome, tipo, campos e opções originais.
- Edição histórica usa a revisão original; campos obrigatórios novos não são exigidos
  retroativamente. Renomear o tipo também preserva seu rótulo nas revisões antigas.
- Filtro por tipo considera o tipo na revisão registrada; filtro por atividade encontra
  todas as revisões pelo ID estável. Explicar isso na interface.
- Arquivar tipo impede novos registros de suas atividades; histórico/correções continuam
  disponíveis. Reativar tipo não reativa atividades arquivadas individualmente.
- Exclusão de ocorrência usa confirmação simples, sem digitação. Cadastro referenciado
  nunca apaga ocorrências em cascata. Não introduzir isolamento familiar inexistente.

### Proposed screens

1. **Categorias de atividade:** listagem, cadastro, edição e arquivamento.
2. **Atividades personalizadas:** lista por tipo, cadastro e editor visual de campos,
   com prévia do formulário; não exigir JSON do usuário.
   O catálogo permite busca por nome e filtros por tipo, área e faixa etária; cada
   ficha apresenta orientações e ação direta **Registrar realização**.
3. **Registrar atividade:** criança atual, escolhas diretas agrupadas por tipo, horário,
   duração, campos próprios e notas; salvar acessível no celular.
4. **Histórico:** filtros, detalhes e ações permitidas; integração ao histórico geral.
5. **Resumo:** última ocorrência e atalho por atividade; estado vazio explícito, sem
   alertas clínicos ou limites de atraso nesta versão.

## Acceptance criteria

- [ ] CA-01: cadastrar Montar e criar → Brincar com blocos e registrar por criança.
- [ ] CA-02: iniciar com término nulo, finalizar calculando duração, recusar ordem invertida e horários futuros.
- [ ] CA-03: validar formatos, obrigatoriedade, zero, falso e opções desconhecidas.
- [ ] CA-04: mudar campos/nome/tipo preservando consulta e edição do histórico antigo.
- [ ] CA-05: arquivar cadastros mantendo histórico; bloquear exclusões referenciadas.
- [ ] CA-06: filtros e recência corretos sobre todo histórico permitido, inclusive vazio.
- [ ] CA-07: bloquear acesso sem permissão, inclusive por ID direto e aos metadados.
- [ ] CA-08: evitar sobrescrita silenciosa em edições concorrentes.
- [ ] CA-09: verificar telas/estados no navegador, desktop/celular, claro/escuro, pt-BR/inglês.
- [ ] CA-10: preservar rotas legadas e dados existentes em SQLite e PostgreSQL.
- [ ] CA-11: pelo menos 95% de cobertura unitária de todo código novo/alterado,
      incluindo frontend; testes de integração medidos separadamente.
- [ ] CA-12: cadastrar ficha com passos e materiais, associar duas áreas, encontrá-la
      pelos filtros e registrar realização sem copiar duração sugerida para duração real.
- [ ] CA-13: preservar versão das instruções e classificações nas realizações antigas;
      tratar faixa ausente, limites de idade e campos de ficha opcionais corretamente.

## Decisions and open questions

| Date       | Decision or open question                                                       | Status                                                                                           |
| ---------- | ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 2026-11-30 | Ampliar e iniciar implementação de atividades personalizadas, incluindo Android | Autorizado pelo usuário após planejamento                                                        |
| 2026-11-30 | Tipos cadastráveis e atividades vinculadas a tipos                              | Proposta baseada nos exemplos                                                                    |
| 2026-11-30 | Campos pertencem à atividade                                                    | Confirmar necessidade de herança de campos do tipo                                               |
| 2026-11-30 | Cadastros compartilhados pela instalação                                        | Confirmar necessidade de atividades exclusivas por criança                                       |
| 2026-11-30 | Repensar os três exemplos iniciais                                              | Usuário pediu uma organização melhor; oito categorias propostas abaixo, ainda sujeitas a revisão |
| 2026-11-30 | Exportação/importação e webhooks                                                | Definir contratos antes de declarar suporte                                                      |
| 2026-11-30 | Catálogo com ficha orientativa inspirado na referência Kinedu                   | Direção incorporada após esclarecimento do usuário                                               |
| 2026-11-30 | Áreas múltiplas, faixa etária e catálogo inicial pronto                         | Proposta; definir curadoria e conteúdo antes de semear dados                                     |

## Outcome

Primeiro incremento implementado: domínio puro, cinco modelos Django e migração
inicial. Testes unitários e integração SQLite registrados em `tasks.md`. Serviços,
API, UI web/Android, PostgreSQL e validação visual permanecem pendentes. Nenhuma
migração foi aplicada ao banco existente; apenas ao banco descartável de testes.

## Development areas and Android execution

Áreas são um cadastro independente e editável, com nome, descrição, ícone e arquivamento;
uma atividade pode ter várias áreas. Proposta inicial:

| Nome apresentado em pt-BR  | Nome de origem em inglês        |
| -------------------------- | ------------------------------- |
| Coordenação motora ampla   | Gross motor coordination        |
| Coordenação motora fina    | Fine motor coordination         |
| Percepção sensorial        | Sensory perception              |
| Cognição e descobertas     | Cognition and discovery         |
| Linguagem e comunicação    | Language and communication      |
| Interação social e emoções | Social interaction and emotions |
| Autonomia e participação   | Independence and participation  |

Exemplo aprovado como fluxo: cadastrar Brincar com bola, associar Coordenação motora
ampla, selecionar a criança no Android, iniciar, finalizar e salvar. Repetir usa o
mesmo cadastro e gera outra realização. Nenhum cronômetro vira contagem regressiva.

- [ ] CA-14: Android recupera início confirmado no servidor após encerrar/reabrir app.
- [ ] CA-15: finalizar salva uma única realização, mesmo após duplo toque ou resposta
      de rede incerta; preservar fim/rascunho ao tentar novamente.
- [ ] CA-16: trocar criança não mistura cronômetros, respostas ou realizações.
- [ ] CA-17: manter a mecânica atual de iniciar/finalizar e campos diretos; comparar
      com o fluxo Android existente e registrar testes de interação.
- [ ] CA-18: categorias e áreas podem ser cadastradas/arquivadas independentemente;
      renomear não altera seus rótulos nas revisões históricas.
