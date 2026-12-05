# Technical Plan

Regras puras em reports.care_analysis; consultas com permissões/relógio/ORM em
reports.care_analysis_queries; apresentação gettext compartilhada pelo endpoint
Ninja, relatório web, app e snapshot PDF. Vue e Flutter apenas exibem os textos
localizados pelo servidor. Sem duplicar fórmulas nos clientes ou migrar dados.

Endpoint de leitura /api/v2/care-insights/ com sessão, criança e data de corte.
Relatórios existentes recebem campo aditivo insights. Resumo alimentar recebe
insights da mamada. PDF persiste as seções e permissões usadas no snapshot.

Testar regras, datas, unidades, amostra, empates, dados ausentes, permissões e
escape HTML; integração separada. Medir arquivos novos e linhas alteradas.
Android: checkout irmão, execução remota isolada em Docker, preservando alterações
preexistentes de branding, versão e traduções.
