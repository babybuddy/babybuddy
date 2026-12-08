# Feeding Measurement Units

Status: completed locally; production release pending.

Registrar unidade da quantidade (mL, L, g, kg, oz, fl oz); preservar registros antigos sem inferir unidade. Mostrar duração da mamada no card quando o método for peito. Separar unidades nos relatórios e incluir no PDF.

Quando o método for peito, ocultar quantidade/unidade e limpar ambos ao salvar; preservar início/fim, duração e lado. Não alterar em lote o histórico existente.

Decisão atual: armazenar somente amount_kind (volume/peso/desconhecido) e amount canônico em litros/gramas. Preferências de volume (mL/L/fl oz US) e peso alimentar (g/kg/oz) no perfil. Conversão na entrada e exibição, preservando registros legados desconhecidos. O campo transitório amount_unit foi substituído antes da publicação.

Refinamento: no perfil métrico a tela usa apenas seletor mL/L/g/kg; amount_kind é inferido da unidade de entrada. Unidade não é persistida no registro. Perfil imperial disponibiliza fl oz US e oz. Peito oculta quantidade e unidade.
