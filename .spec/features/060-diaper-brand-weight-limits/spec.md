# 060 — Diaper Brand Weight Limits

- Status: implemented locally; connected Android visual verification pending
- Created: 2026-12-07
- Branch: feature/diaper-brand-weight-limits, based on master c0f600c2.
- Related: [plan](plan.md), [tasks](tasks.md), [size forecasting](../058-diaper-size-forecast-and-rash/spec.md).

## Scope

Usuário confirmou marca e limites mínimo/máximo em kg de RN a XXG por criança,
com restauração do padrão. A edição fica no perfil da criança, na web e Android.
A feature 059 de permissões foi salva em branch separada e não é dependência.

Sem personalização, preservar as médias existentes. A configuração personalizada
é exclusiva daquela criança e altera somente a referência comercial usada pela
previsão de troca de tamanho. Estoque, consumo, pesos medidos, curvas OMS e perfil
de outras crianças permanecem independentes.

## Contract

- Marca/modelo opcional, até 120 caracteres; modo padrão ou personalizado.
- Sete tamanhos existentes, cada limite pode ficar em branco (aberto).
- Valores finitos com até duas casas decimais e até 99999,99 kg (limite técnico): mínimo >=0, máximo >0; se ambos informados, mínimo < máximo.
  Faixas podem se sobrepor entre tamanhos, conforme embalagens comerciais.
- Referência personalizada identificada como informada no perfil; não atribuir
  seus valores às marcas/fontes da média original.
- Restaurar padrão e salvar limpa a personalização. Clientes antigos que omitem
  os campos novos preservam a configuração existente.
- Reutilizar autorização de edição do perfil, transação e validação no servidor.
- API Ninja de formulário existente recebe os novos campos; rotas legadas seguem
  compatíveis. Projeção da previsão acrescenta identificação da referência.

## Method and evidence

Preservar a metodologia da feature 058. São limites comerciais informados pelo
usuário, em kg, sem faixa etária clínica ou limiar OMS. A referência matemática
NIST/SEMATECH e-Handbook §4.1.4.1 foi consultada em 2026-12-07:
https://www.itl.nist.gov/div898/handbook/pmd/section1/pmd141.htm.

A reta usa as duas últimas datas distintas: r=(peso2-peso1)/dias; peso estimado
hoje=peso2+r*dias_desde_peso2; dias até limite=ceil((máximo-peso_estimado)/r).
A mudança é substituir o máximo médio pelo configurado, quando personalizado.
O mínimo é mostrado como referência comercial e não altera a fórmula da data.
Não há recomendação clínica/OMS de tamanho comercial adotada. A reta é análise
descritiva, não previsão de crescimento OMS; pode extrapolar mal e é sensível
às duas observações. Sem novo corte de horizonte, conforme decisão anterior.
Preservar tratamento de duplicatas, unidades, datas futuras, valores inválidos,
ganho não positivo, dados insuficientes e limites abertos descrito na feature 058.

## Acceptance

- [x] Editar e reabrir perfil mantém marca/faixas apenas na criança selecionada.
- [x] Novo máximo altera a previsão; restauração recupera a média anterior.
- [x] Campos ausentes em clientes antigos não apagam personalização.
- [x] Erros/negação de permissão não gravam dados parciais.
- [x] Unitários >=95% do código alterado; integração e migrações separadas.
- [x] Inspecionar perfil clássico antes do Nuxt, claro/escuro e móvel.
- [x] Registrar explicitamente validação Android disponível e limitações.
