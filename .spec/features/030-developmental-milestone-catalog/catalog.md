# Developmental Milestone Catalog

Catálogo editorial inicial, consultado em **2026-11-30**. São **58 registros**,
organizados por referência. Não é uma lista exaustiva de todas as idades dessas
instituições nem um instrumento de diagnóstico. Os textos são adaptações
editoriais, não traduções oficiais aprovadas pelas instituições.

## Sources and coverage

| Source ID | Referência e versão                                                                                                                                                                                                 | Localização utilizada                                                                  | Cobertura desta entrega                              |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| BR2024    | [Ministério da Saúde, Caderneta da Criança — Menina, 7ª edição, 2024](https://bvsms.saude.gov.br/bvs/publicacoes/caderneta_crianca_menina_passaporte_cidadania_7ed.pdf#page=83)                                     | Página impressa 81, página 83 do PDF; quadro e faixas coloridas conferidos visualmente | Os 16 itens do quadro do nascimento aos 6 meses      |
| WHO2006   | [WHO Motor Development Study, tabela de janelas de aquisição, 2006](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/motor-development-milestones/mm_windows_table.pdf) | Página 1; colunas Left-bound e Right-bound, não os intervalos de confiança             | Os seis marcos motores                               |
| CDC4      | [CDC, Milestones by 4 Months](https://www.cdc.gov/act-early/milestones/4-months.html)                                                                                                                               | Seção What most babies do by 4 months; atualização informada em Page Info: 2026-05-16  | Os 13 itens da lista                                 |
| CDC6      | [CDC, Milestones by 6 Months](https://www.cdc.gov/act-early/milestones/6-months.html)                                                                                                                               | Seção What most babies do by 6 months; atualização informada em Page Info: 2026-05-16  | Os 12 itens da lista                                 |
| UNICEF6   | [UNICEF Parenting, developmental milestones at 6 months](https://www.unicef.org/parenting/child-development/your-babys-developmental-milestones-6-months)                                                           | Seções social, comunicação, cognitiva e motora; sem edição identificada                | Seleção de seis itens                                |
| AU        | [Pregnancy, Birth and Baby / Healthdirect Australia, How your baby learns — birth to 3 years](https://www.pregnancybirthbaby.org.au/babies/growth-and-development/how-your-baby-learns-birth-to-3-years)            | Seção Learning to move; sem edição identificada                                        | As cinco faixas motoras; itens compostos preservados |

A edição brasileira consultada é a versão Menina. Não inferir diferenças entre
sexos nem equivalência com outra edição sem conferência. A referência da OMS
não é um catálogo de linguagem ou desenvolvimento social.

## Age semantics

Todas as idades abaixo estão em meses. A vírgula é apenas a apresentação em
português; futuros dados estruturados devem usar valores decimais numéricos.

| Tipo (`age_reference_type`) | Significado                                                                       | Representação futura                                                      |
| --------------------------- | --------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| `assessment_band`           | Faixa do quadro brasileiro de acompanhamento; não é uma janela estatística da OMS | `age_min_months` e `age_max_months` preenchidos                           |
| `achievement_window`        | Janela de aquisição da OMS, entre percentis 1 e 99                                | Dois limites preenchidos; não usar os limites dos intervalos de confiança |
| `by_age`                    | CDC: habilidade observada em pelo menos 75% das crianças até a idade indicada     | Mínimo nulo; máximo igual à idade indicada                                |
| `at_age`                    | Descrição do UNICEF para aquela idade, sem percentil atribuído                    | Mínimo nulo; máximo igual à idade de referência                           |
| `guidance_band`             | Faixa de orientação da referência australiana                                     | Dois limites preenchidos; sem percentil atribuído                         |

Não preencher limite inferior desconhecido com zero. Não calcular média entre
fontes, converter estes valores automaticamente em dias ou usar a última idade
como diagnóstico de atraso. A política de idade corrigida para prematuros ainda
precisa ser especificada antes de qualquer cálculo por criança.

## Milestones

`text_en` é também o futuro **gettext `msgid`**. A última coluna contém o
**`msgstr` proposto para pt-BR**. `code` identifica a linha, não a tradução.
As traduções estão documentadas aqui, ainda não instaladas no aplicativo.

### Brazil — BR2024 — assessment_band

| Marco (`code`)       | Período | Fonte  | `text_en` / `msgid`                 | `msgstr` pt-BR                                        |
| -------------------- | ------- | ------ | ----------------------------------- | ----------------------------------------------------- |
| `br_flexed_posture`  | 0–1     | BR2024 | Bent limbs, head turned sideways.   | Membros flexionados, cabeça lateralizada.             |
| `br_watches_face`    | 0–1     | BR2024 | Watches a face.                     | Observa um rosto.                                     |
| `br_reacts_to_sound` | 0–1     | BR2024 | Reacts to sound.                    | Reage ao som.                                         |
| `br_lifts_head`      | 0–1     | BR2024 | Lifts head when prone.              | Eleva a cabeça de bruços.                             |
| `br_social_smile`    | 1–2     | BR2024 | Smiles in response.                 | Sorri em resposta.                                    |
| `br_opens_hands`     | 1–2     | BR2024 | Opens hands spontaneously.          | Abre as mãos espontaneamente.                         |
| `br_vocalizes`       | 1–2     | BR2024 | Vocalizes beyond crying.            | Vocaliza além do choro.                               |
| `br_moves_limbs`     | 1–2     | BR2024 | Actively moves limbs.               | Movimenta ativamente os membros.                      |
| `br_social_response` | 2–4     | BR2024 | Responds to social interaction.     | Responde à interação social.                          |
| `br_holds_objects`   | 2–4     | BR2024 | Grasps an offered object.           | Segura um objeto oferecido.                           |
| `br_laughs_aloud`    | 2–4     | BR2024 | Vocalizes and laughs aloud.         | Vocaliza e gargalha.                                  |
| `br_forearm_support` | 2–4     | BR2024 | Raises head on forearms when prone. | De bruços, eleva a cabeça apoiando-se nos antebraços. |
| `br_reaches_objects` | 4–6     | BR2024 | Reaches for objects.                | Busca objetos.                                        |
| `br_mouths_objects`  | 4–6     | BR2024 | Brings objects to mouth.            | Leva objetos à boca.                                  |
| `br_locates_sound`   | 4–6     | BR2024 | Turns toward sounds.                | Vira-se para os sons.                                 |
| `br_rolls_to_tummy`  | 4–6     | BR2024 | Rolls onto tummy.                   | Vira de barriga para baixo.                           |

O contexto de bruços de `br_forearm_support` é obrigatório na futura apresentação.
A tabela resume os itens; os procedimentos de avaliação permanecem
na fonte. Em particular, o item de rolar nesta página observa costas → barriga.

### WHO — WHO2006 — achievement_window

| Marco (`code`)                 | Período  | Fonte   | `text_en` / `msgid`                 | `msgstr` pt-BR                  |
| ------------------------------ | -------- | ------- | ----------------------------------- | ------------------------------- |
| `who_sitting_without_support`  | 3,8–9,2  | WHO2006 | Sits independently without support. | Senta sem apoio.                |
| `who_standing_with_assistance` | 4,8–11,4 | WHO2006 | Stands while supported.             | Fica em pé com apoio.           |
| `who_hands_knees_crawling`     | 5,2–13,5 | WHO2006 | Crawls using hands and knees.       | Engatinha sobre mãos e joelhos. |
| `who_walking_with_assistance`  | 6,0–13,7 | WHO2006 | Takes steps with support.           | Dá passos com apoio.            |
| `who_standing_alone`           | 6,9–16,9 | WHO2006 | Stands independently.               | Fica em pé sem apoio.           |
| `who_walking_alone`            | 8,2–17,6 | WHO2006 | Walks independently.                | Anda sem ajuda.                 |

### CDC — CDC4 — by_age

| Marco (`code`)         | Período | Fonte | `text_en` / `msgid`                                           | `msgstr` pt-BR                                             |
| ---------------------- | ------- | ----- | ------------------------------------------------------------- | ---------------------------------------------------------- |
| `cdc_attention_smile`  | Até 4   | CDC4  | Initiates a smile to attract attention.                       | Sorri espontaneamente para chamar atenção.                 |
| `cdc_chuckles`         | Até 4   | CDC4  | Gives a small chuckle during playful interaction.             | Dá risadinhas durante a interação.                         |
| `cdc_seeks_attention`  | Até 4   | CDC4  | Seeks attention through gaze, movement or vocalization.       | Busca atenção com olhar, movimentos ou sons.               |
| `cdc_coos`             | Até 4   | CDC4  | Produces drawn-out vowel sounds.                              | Produz sons prolongados de vogais.                         |
| `cdc_vocal_reply`      | Até 4   | CDC4  | Answers speech with vocalizations.                            | Responde à fala com vocalizações.                          |
| `cdc_turns_to_voice`   | Até 4   | CDC4  | Turns toward a caregiver's voice.                             | Vira a cabeça para a voz do cuidador.                      |
| `cdc_anticipates_milk` | Até 4   | CDC4  | Opens the mouth at the sight of breast or bottle when hungry. | Abre a boca ao ver o peito ou a mamadeira quando tem fome. |
| `cdc_watches_hands`    | Até 4   | CDC4  | Studies their own hands.                                      | Observa as próprias mãos com interesse.                    |
| `cdc_steady_head`      | Até 4   | CDC4  | Keeps the head stable without head support while being held.  | Mantém a cabeça firme sem apoio quando está no colo.       |
| `cdc_holds_placed_toy` | Até 4   | CDC4  | Keeps hold of a toy placed in their hand.                     | Segura um brinquedo colocado em sua mão.                   |
| `cdc_swats_toys`       | Até 4   | CDC4  | Swipes an arm toward toys.                                    | Movimenta o braço em direção aos brinquedos.               |
| `cdc_hands_to_mouth`   | Até 4   | CDC4  | Moves their hands up to their mouth.                          | Leva as mãos até a boca.                                   |
| `cdc_forearm_push`     | Até 4   | CDC4  | Raises the upper body on forearms while lying face down.      | De bruços, eleva o tronco apoiando-se nos antebraços.      |

### CDC — CDC6 — by_age

| Marco (`code`)             | Período | Fonte | `text_en` / `msgid`                                | `msgstr` pt-BR                                         |
| -------------------------- | ------- | ----- | -------------------------------------------------- | ------------------------------------------------------ |
| `cdc_familiar_people`      | Até 6   | CDC6  | Recognizes people seen regularly.                  | Reconhece pessoas de seu convívio.                     |
| `cdc_mirror_interest`      | Até 6   | CDC6  | Enjoys watching their reflection.                  | Gosta de observar o próprio reflexo.                   |
| `cdc_laughs`               | Até 6   | CDC6  | Expresses amusement through laughter.              | Expressa diversão com risadas.                         |
| `cdc_sound_turns`          | Até 6   | CDC6  | Alternates vocalizations with a caregiver.         | Alterna vocalizações com o cuidador.                   |
| `cdc_raspberries`          | Até 6   | CDC6  | Blows air with the tongue sticking out.            | Sopra com a língua para fora.                          |
| `cdc_squeals`              | Até 6   | CDC6  | Produces high-pitched squeals.                     | Emite gritinhos agudos.                                |
| `cdc_oral_exploration`     | Até 6   | CDC6  | Explores objects using the mouth.                  | Explora objetos com a boca.                            |
| `cdc_reaches_desired_toy`  | Até 6   | CDC6  | Extends a hand to take a wanted toy.               | Estende a mão para pegar um brinquedo desejado.        |
| `cdc_refuses_food`         | Até 6   | CDC6  | Signals refusal of more food by shutting the lips. | Fecha os lábios para indicar que não quer mais comida. |
| `cdc_tummy_to_back`        | Até 6   | CDC6  | Turns over from face down to face up.              | Vira de barriga para baixo para barriga para cima.     |
| `cdc_straight_arm_push`    | Até 6   | CDC6  | Raises the body on extended arms while face down.  | De bruços, ergue o corpo com os braços estendidos.     |
| `cdc_sitting_hand_support` | Até 6   | CDC6  | Uses their hands for balance while seated.         | Apoia-se nas mãos para equilibrar-se ao sentar.        |

### UNICEF — UNICEF6 — at_age

| Marco (`code`)               | Período | Fonte   | `text_en` / `msgid`                                     | `msgstr` pt-BR                                             |
| ---------------------------- | ------- | ------- | ------------------------------------------------------- | ---------------------------------------------------------- |
| `unicef_distinguishes_faces` | Aos 6   | UNICEF6 | Begins distinguishing known faces from unfamiliar ones. | Começa a distinguir rostos conhecidos de desconhecidos.    |
| `unicef_recognizes_name`     | Aos 6   | UNICEF6 | Recognizes and responds to their name.                  | Reconhece e responde ao próprio nome.                      |
| `unicef_sound_response`      | Aos 6   | UNICEF6 | Answers a sound with a vocal response.                  | Responde a sons vocalizando.                               |
| `unicef_transfers_objects`   | Aos 6   | UNICEF6 | Moves an object from one hand to the other.             | Passa um objeto de uma mão para a outra.                   |
| `unicef_begins_sitting`      | Aos 6   | UNICEF6 | Begins sitting independently.                           | Começa a sentar sem apoio.                                 |
| `unicef_rolls_both_ways`     | Aos 6   | UNICEF6 | Turns from back to tummy and from tummy to back.        | Vira de costas para a barriga e da barriga para as costas. |

### Australia — AU — guidance_band

| Marco (`code`)         | Período | Fonte | `text_en` / `msgid`                       | `msgstr` pt-BR                                 |
| ---------------------- | ------- | ----- | ----------------------------------------- | ---------------------------------------------- |
| `au_early_movement`    | 3–5     | AU    | Moves limbs and rolls sideways.           | Movimenta os membros e rola para os lados.     |
| `au_sits_holds_toys`   | 6–9     | AU    | Sits and grasps toys.                     | Senta e segura brinquedos.                     |
| `au_crawls_pulls_up`   | 9–12    | AU    | Crawls and pulls up into standing.        | Engatinha e se puxa para ficar em pé.          |
| `au_walks_squats`      | 12–24   | AU    | Walks and squats during play.             | Anda e se agacha para brincar.                 |
| `au_runs_climbs_pulls` | 24–36   | AU    | Runs, goes upstairs and pulls bulky toys. | Corre, sobe escadas e puxa brinquedos grandes. |

## Translation contract

- Usar Django gettext e os catálogos existentes `locale/<language>/LC_MESSAGES/django.po`.
- `text_en` corresponde literalmente ao `msgid`; `msgstr` pt-BR pertence ao catálogo
  `locale/pt_BR/LC_MESSAGES/django.po`, não a strings hard-coded do frontend.
- O `code` continua estável quando houver correções editoriais. Mudanças no `msgid`
  exigem atualização/revisão das traduções. Não usar o texto traduzido como chave de dados.
- Na futura implementação, declarar cada texto inglês como literal extraível por
  `gettext_lazy` ou por um registro estático equivalente. `gettext(row.text_en)`
  sozinho não permite que `makemessages` descubra strings guardadas no banco.
- Reutilizar a ponte de mensagens Django → Nuxt de `dashboard/workspace/i18n.py`.
  Datas, números e rótulos de idade devem seguir o idioma ativo, com interpolação.
- A coluna pt-BR é uma proposta editorial. Outros idiomas usam o inglês como
  fallback até existir tradução no respectivo catálogo.

## Data contract for the next implementation

| Campo                                                           | Responsabilidade                                                                                                                  |
| --------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `code`                                                          | Identificador estável da linha específica de uma referência                                                                       |
| `text_en`                                                       | Texto em inglês e identificador gettext                                                                                           |
| `domain`                                                        | Classificação editorial futura; não atribuir como categoria oficial da fonte                                                      |
| `age_reference_type`                                            | Semântica descrita acima                                                                                                          |
| `age_min_months`, `age_max_months`                              | Limites numéricos, com mínimo nulo quando desconhecido                                                                            |
| `source_id`                                                     | Referência versionada, resolvida no registro de fontes                                                                            |
| `source_url`, `source_version`, `source_locator`, `accessed_on` | Metadados do registro de fontes, compartilhados por suas linhas                                                                   |
| `source_text_original`                                          | Texto original quando houver permissão de reprodução; registrar antes de publicar traduções brasileiras como equivalentes à fonte |
| `editorial_status`                                              | Distinguir rascunho, revisão editorial e disponibilidade no aplicativo                                                            |

Não unificar automaticamente itens parecidos: rolar em uma direção, rolar em
ambas e começar a sentar são observações distintas. Tampouco marcar um item de
outra referência como atingido por inferência. O registro por criança, data de
observação, permissões, idade corrigida e eventual equivalência entre referências
serão definidos na implementação, sem alterar este histórico de fontes.
