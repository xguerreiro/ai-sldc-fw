---
skill: "delivery-metrics"
use_when: "No closeout, ao gravar o registro de auditoria. E ao gerar o relatório de métricas (.ai/commands/metrics-report.md)."
loads: [".ai/templates/audit-record.md", ".ai/deliveries/<delivery-id>/delivery-state.json"]
avoid_loading: ["o diff", "código fonte", "entregas em andamento quando o alvo é o relatório", "reviews intermediárias"]
---

# Skill: métricas da entrega

## Objetivo

Preencher o bloco `metrics` do registro de auditoria com dados **determinísticos ou já
registrados** — e **nada mais**.

**Métrica mede entrega, nunca pessoa.** E **número sem fonte é fabricação**: o que o coletor
não consegue medir sai `null`, não estimado.

## Entrada mínima

- O **estado da entrega**: `transitions` (de onde sai todo lead time) e `usage_log` (de onde
  saem os tokens, e que só contém números reportados com `source`).
- Os **números de PR** da entrega no GitHub, para `.ai/metrics/collect.sh`.

## Protocolo

1. **Rode o coletor.** `bash .ai/metrics/collect.sh <PR> [<PR>…]`. Ele é determinístico e
   **nunca estima**: sem `gh`, todo campo que dependeria dele sai `null`, com o motivo
   declarado na própria saída (`_nao_coletado`). Copie os números e copie as entradas de
   `sources` que ele declarou.

2. **Derive o lead time das `transitions`.** É offline, e é a razão de a cadeia ser
   append-only com timestamps estritamente crescentes:
   - `lead_time_total_hours` — do `at` da primeira transição ao da última;
   - `lead_time_by_phase_hours` — por par de estados consecutivos, somando os intervalos de
     cada fase;
   - `human_wait_hours` — soma dos intervalos em que o estado era
     `WAITING_HUMAN_CHECKPOINT`, `WAITING_HUMAN_REVIEW` ou `BLOCKED_BY_REQUIRED_FOLLOW_UP`.

   Declare `{"lead_time": "transitions"}` em `sources`.

   **Cadeia com buraco não produz lead time.** Se `.ai/metrics/verify.sh` (camada 1) acusa a
   cadeia, os três campos saem `null`: derivar duração de uma cadeia que o verificador
   recusou é produzir número a partir de dado que já se sabe quebrado.

3. **Copie `usage_log` para `tokens_by_model`**, agrupando por `model` e somando
   `tokens_in` e `tokens_out`. `usage_log` **só contém números reportados com `source`**;
   herde aquele `source` em `metrics.sources`.

   **Nunca estime token.** `usage_log` vazio produz `tokens_by_model: {}` e nenhuma entrada
   em `sources` — que é a declaração honesta de "o harness não reportou".

4. **Copie o que já está registrado no estado:**
   - `regressions_detected` — a contagem de `regressions_detected[]`, fonte
     `delivery-state.json`;
   - `followups_required_created` e `followups_required_closed` — de `follow_ups{}`, contando
     os que têm `required_before_closeout` diferente de `false`, e dentre eles os que estão
     em `done`. Essa razão é a **conversão em dívida** da entrega.

5. **O que não tem fonte fica `null`.** Em particular `ci_green_first_try`: não existe fonte
   determinística para "a PRIMEIRA execução foi verde", e derivá-lo do estado da **última**
   execução responderia outra pergunta. `null` aqui não é lacuna — é o valor correto.

6. **Declare `sources`.** Todo número **preenchido** tem entrada correspondente, e o
   casamento é por família (`{"prs": …}` cobre `prs_total`). **Número sem fonte é achado**
   (`metrics-source-required`), não métrica. `null` **não** exige fonte: não há medição a
   creditar.

## Saída esperada

- o bloco `metrics` do `.ai/deliveries/_archive/<delivery-id>-audit.json`, com `sources`
  preenchido e **todo campo não medido em `null`**;
- nenhum campo removido do bloco: campo ausente seria indistinguível de campo que o
  consumidor esqueceu de preencher.

## Proibições

As três são absolutas, e cada uma existe por uma razão que não é de estilo.

1. **Nenhum ranking ou recorte por pessoa.** Autor, revisor e aprovador **não entram** no
   bloco `metrics` — nem como campo, nem como chave, nem "anonimizados". Num time pequeno a
   reidentificação é trivial, e a regra é `audit-no-person`.

   O motivo é de incentivo: medição que recorta por pessoa muda o que as pessoas escrevem no
   artefato que produz a medição. Um `request_changes` por revisor transforma a revisão num
   número sobre quem revisa, e o caminho mais curto para melhorar o número é revisar menos.

2. **Nenhum índice composto único.** Não existe "score de qualidade da entrega". Lead time,
   custo e qualidade aparecem **sempre lado a lado**, nunca somados num número. Índice
   composto esconde qual das três mudou, e é precisamente isso que alguém precisa saber.

3. **Nunca use o relatório como gate.** Nenhuma decisão de merge, fechamento ou release é
   tomada a partir de `metrics`. Métrica é insumo de conversa; gate é
   `.ai/agent/state-machine.md` e `.ai/agent/human-gates.md`.

Ver `docs/decisions/DEC-008-metrica-mede-entrega.md` no repositório do framework, com a
consequência negativa aceita: o relatório é menos "apresentável" e não serve para comparar
times — deliberado.

## Limites

- **O lint afere `sources`, não a veracidade da fonte.** `{"prs": "collect.sh"}` passa
  mesmo que o coletor nunca tenha rodado. O que reduz isso é o coletor **imprimir** o que
  coletou e o que não coletou, e a saída dele ser copiada em vez de digitada.
- **Não existe amostra suficiente numa entrega.** Tendência, P50 e P85 são do relatório
  (`.ai/commands/metrics-report.md`), que só os calcula com `n >= 10` no level. Abaixo
  disso, dado cru e a frase que o diz.
- **Esta skill não exporta nada para fora do repositório.** Dashboard e série temporal não
  existem nesta versão, e um número que sai do repositório deixa de ter o `sources` ao lado.
