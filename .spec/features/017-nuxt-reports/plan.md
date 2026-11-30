# 017 — Technical Plan

Reutilizar os geradores Plotly existentes com retorno opcional de Figure, mantendo
HTML/JS como retorno padrão clássico. Serviços de reports consultam ORM e verificam
permissões; catálogo declara modelo, cálculo e título. Ninja apenas adapta entradas
e erros. Nuxt recebe dados JSON e renderiza sem executar HTML/JavaScript do servidor.
Componente compartilhado adapta estilos aos tokens existentes e idioma da sessão.
Nenhuma migration ou conversão de banco. Preservar ordem e filtros clássicos.
Testar serviços com ORM e geradores simulados, endpoints, adaptação visual e componentes.
Complementar com regressões reais dos geradores e inspeção no navegador.

## Final implementation

- `reports/catalog.py`: definições imutáveis de relatório e modelo necessário.
- `reports/services.py`: permissões, expiração de acesso, consultas completas por
  criança, seleção de percentis e serialização no fuso da sessão.
- `api_v2/reports.py`: schemas tipados, sessão herdada explicitamente de NinjaAPI,
  respostas 403/404/422 e somente métodos GET.
- `reports/graphs/*`: retorno opcional de Figure, preservando a interface clássica.
  Correções de intervalo e soma de sono testadas com queries em memória.
- `ReportsWorkspace`: categorias, seleção, períodos, estados e tabela.
- `ReportChart`: carregamento tardio, tema, lifecycle, legendas acessíveis e PNG.
- `lib/reports.ts`: transformação de apresentação pura, sem HTTP ou Vue.

A nova paleta é limitada à seção de relatórios. Não houve mudança dos tokens
compartilhados nem do design aprovado das outras telas. Testes usam mocks nos
limites de ORM, HTTP, observadores do browser e biblioteca gráfica, mantendo
cálculos e transformações reais. Dados sintéticos são exclusivos da prévia.
