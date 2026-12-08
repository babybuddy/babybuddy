# 028 — Narrative PDF Reports

Status: completed (web and Jatobá preview). Created: 2026-11-30.

## Objective

Relatório infográfico da criança selecionada com períodos de 7, 30 ou 90 dias,
data final ajustável e somente informações sustentadas por registros. Narrativa
localizada, sem diagnósticos, inferência de ausência de cuidados ou dados inventados.
Histórico privado por solicitante, geração assíncrona e download autenticado.

## Decisions

Uma imagem/container distroless com Nginx, Django, Celery e Valkey. CELERY_ENABLED
controla somente Celery. VALKEY_URL vazia inicia interno, preenchida usa externo.
CELERY_BROKER_URL sobrescreve o broker; fallback VALKEY_URL e depois interno.
PDFs e fila persistentes em /config. Banco SQLite/PostgreSQL preservado.
Não atualizar Android nesta feature: contrato API disponível para integração futura.

## Acceptance

- Conteúdo omitido quando insuficiente; dias ausentes nunca tratados como zero cuidados.
- Permissões verificadas na consulta e novamente na geração/download.
- Fila recuperável, tarefas idempotentes, erros visíveis e sem fallback externo silencioso.
- Testes unitários >=95%, integração, renderização PDF e revisão web desktop/mobile.
- Build distroless e upgrade em volume existente, sem alteração dos cuidados da família.

## Scope updates

O usuário pediu manter todos os idiomas existentes (28 opções em LANGUAGES),
incluindo CJK e hebraico. Renderização alterada para WeasyPrint/Pango com fontes
Noto incorporadas, HTML escapado e busca de recursos externos bloqueada.
Também pediu IMC estimado no PDF e nas telas do aplicativo: reaproveitar a regra
de peso e altura (a regra foi posteriormente ampliada pela feature 029 para ±5 dias), sem gravar valores derivados ou
classificar clinicamente. A interface corrente é a web Nuxt, incluindo mobile.

Curvas OMS no PDF e nas telas de medidas: IMC estimado, peso, altura e perímetro
cefálico. P3/P15/P50/P85/P97, sexo do perfil, idade corrigida seguindo comportamento
existente quando data prevista é posterior ao nascimento. Sem extrapolação.

Ajuste solicitado: nome visível apenas BMI/IMC, sem o qualificativo no título.
A explicação da fórmula e das medidas de origem permanece disponível.
