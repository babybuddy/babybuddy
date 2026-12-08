# Countdown Activities

No frontend Nuxt, abra **Timers**. Em **Nova contagem reutilizável**, informe o
motivo e a duração de 1 a 1440 minutos. Por exemplo, salve “Arroto” com 20 minutos.
Selecione a criança no cabeçalho e toque em **Iniciar** no cartão salvo. Reutilize
o mesmo cartão nas próximas vezes; não é necessário recadastrar o motivo.

A contagem mostra o tempo restante e o horário previsto de término. Recarregar
ou fechar a página não altera o prazo. Ao terminar, o servidor salva a execução
no Histórico, onde **Adicionar notas** permite registrar observações posteriores.
Conclusão significa somente que o intervalo terminou, não que o bebê arrotou.

**Cancelar contagem** preserva o registro como cancelado com sua duração efetiva.
Editar ou arquivar um cadastro não muda execuções anteriores. Desmarcar **Cadastro
ativo** arquiva o modelo; marque novamente para reativá-lo. Cronômetros tradicionais
continuam na mesma seção, abaixo das contagens regressivas.

Em **Notificações das contagens**, escolha **Ativar neste dispositivo** e aceite
a solicitação do Chrome. O aplicativo confirma ativação apenas após salvar a
inscrição. A página precisa de contexto seguro (HTTPS, ou localhost para teste).
O endereço 127.0.0.1 do computador não é um endereço acessível pelo celular.

O aviso depende de suporte/permissão e das condições de segundo plano do aparelho.
O registro da conclusão independe do sucesso do push. Após sair da conta, esse
canal deixa de receber avisos; ative-o novamente quando entrar. Use **Desativar**
para revogar um dispositivo cadastrado.
