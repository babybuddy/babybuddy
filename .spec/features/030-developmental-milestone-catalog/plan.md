# 030 — Technical Plan

Reference: [specification](spec.md).

## Proposed solution

Manter nesta etapa um catálogo Markdown revisável junto à especificação. Fontes
são identificadas por códigos e resolvidas para URL, versão, seção/página e data
de consulta. O corpo contém texto inglês, tradução pt-BR e período com semântica
explícita; não cria dependência de rede em runtime.

Na futura implementação, o catálogo é uma entrada de domínio sem dependência de
HTTP. Casos de uso coordenam seleção de referência e observações por criança;
persistência fica nos modelos Django, autorização na apresentação Ninja e regras
reutilizáveis fora dos handlers. Esta separação é proposta, não código entregue.
Novos endpoints usarão `/api/v2/`, autenticação e autorização explícitas.

O texto em inglês será declarado em registro estático extraível por gettext.
Uma tradução dinâmica de strings do banco não substitui a extração de mensagens.
A apresentação reaproveitará a ponte Django/Nuxt existente e o idioma ativo.
Observações por criança não serão deduzidas de outros marcos parecidos.

## Impacts

Somente documentação: nova pasta de especificação e linha no índice. Preservar
as alterações preexistentes no checkout. Sem migrations, chamadas de API,
modificação de telas, mudança de deploy ou alteração de contratos públicos.

## Implementation sequence

1. Conferir convenções e internacionalização existente.
2. Ler referências oficiais; conferir visualmente faixas no PDF brasileiro.
3. Registrar cobertura, linhas editoriais e distinções das idades.
4. Validar códigos, estrutura, contagens, fontes e integridade dos documentos.
5. Atualizar índice e evidências.

## Validation strategy

Validação documental via `uv run python` para estrutura da tabela, unicidade,
contagem por fonte e correspondência de períodos brasileiros/OMS; `git diff
--check` para whitespace. Conferência humana dos textos com as seções citadas.

Não há código de produção novo ou modificado nesta entrega. Testes unitários,
95% de cobertura, testes de API e inspeção de telas não se aplicam a documentação.
Quando houver implementação, testes e cobertura serão requisitos daquela entrega.

## Risks and technical follow-ups

- Textos adaptados e traduções são editoriais, não validados pelas instituições.
- O catálogo cobre recortes explícitos; ampliar idades antes de prometer cobertura integral.
- Revisões de fontes devem manter rastreabilidade, sem reescrever silenciosamente registros.
- Confirmar permissão e atribuição ao reproduzir textos originais integralmente.
- Definir política de prematuridade, categorias de domínio e registro por criança.
- Não transformar estes períodos em classificações clínicas automáticas.
