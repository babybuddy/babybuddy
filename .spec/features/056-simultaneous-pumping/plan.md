# 056 — Technical Plan

Regras puras em core/simultaneous_pumping.py; aplicação/ORM em
simultaneous_pumping_service.py; integração de formulários no mixin
SimultaneousPumpingFields, reutilizando a transação de CoreModelForm.save.
Migração 0060 aditiva, OneToOne opcional e método/unidade sem backfill presumido.
Projeção de histórico separada e sensível a permissões.

Manter endpoints Ninja de workspace e contratos legados. Cliente Flutter usa
capacidade projetada pelo formulário, preserva rascunhos e nunca repete escrita
automaticamente. Histórico/edição usam o mesmo recurso.

Validar regras, autorização, serviço e formulário com mocks de persistência;
integrações ORM/HTTP verificam rollback, timer, unicidade e leitura/edição.
Medir exclusivamente a suíte unitária nos quatro módulos novos, mais linhas
executáveis adicionadas em modelos/forms/read_model. Regressões de breast-side,
food catalog e workspace. Execução uv run no Docker Jatobá com fontes isolados.
