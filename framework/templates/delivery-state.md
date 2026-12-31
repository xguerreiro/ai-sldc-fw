# Estado da entrega — documentação e esqueleto canônico

> **Nome do arquivo da instância: `delivery-state.json`**, dentro de
> `.ai/deliveries/<delivery-id>/` — por exemplo
> `.ai/deliveries/FEATURE-001/delivery-state.json`.
>
> A instância é **JSON**, nunca markdown: um `delivery-state.md` em diretório de entrega é
> achado de erro e bloqueia o instalador.

## Por que JSON

Escreva o estado em JSON que `json.load` aceite, nunca em YAML nem em markdown. A decisão
está em `docs/decisions/DEC-003-estado-json-e-tolerancia.md`, no repositório do framework.

## Esqueleto

O bloco abaixo é a **fonte única dos enums** dos campos que ele declara. Copie-o, troque
cada placeholder por um valor e não acrescente campo que ele não declare.

```json
{
  "schema_version": "2.0",
  "updated_at": "<ISO 8601 UTC, ex: 2026-01-15T10:15:00Z>",
  "updated_by": "<agent-id ou user, opcional>",
  "id": "FEATURE-001",
  "title": "<título>",
  "status": "NEW|DISCOVERY|CLASSIFIED|PLANNING|WAITING_HUMAN_CHECKPOINT|TASKING|READY_FOR_IMPLEMENTATION|IMPLEMENTING_TASK|VERIFYING_TASK|PREPARING_PR|REVIEWING_PR|WAITING_HUMAN_REVIEW|MERGED_OR_ACCEPTED|CLOSEOUT|DONE|BLOCKED|BLOCKED_BY_REQUIRED_FOLLOW_UP|BLOCKED_BY_REGRESSION",
  "level": "1|2|3|4|5",
  "risk": "low|medium|high|critical",
  "current_stage": "<stage>",
  "transitions": [],
  "usage_log": [],
  "assumptions": [],
  "open_questions": [],
  "planning": {
    "clarification_done": false,
    "has_contract_change": false,
    "has_schema_change": false,
    "has_new_dependency": false,
    "writes_third_party": false,
    "contract_check_done": false,
    "gate1_approved": false,
    "spec_review_done": false,
    "design_doc_done": false,
    "delivery_map_done": false,
    "pr_strategy_done": false,
    "risk_review_done": false,
    "is_operational": false,
    "rollback_plan_done": false
  },
  "human_checkpoints": {
    "CHK-001": {
      "title": "<título>",
      "gate": "1|2|3|4",
      "obrigatorio": true,
      "status": "pending|approved|rejected",
      "decision": null,
      "decision_quote": null,
      "decision_ref": null
    }
  },
  "artifacts": {
    "context_discovery": "pending|done|not_required",
    "classification": "pending|done",
    "clarification": "pending|done|not_required",
    "contract_check": "pending|done|not_required",
    "spec": "pending|done|not_required",
    "task_slicing": "pending|done|not_required",
    "spec_review": "pending|done|not_required",
    "design_doc": "pending|done|not_required",
    "delivery_map": "pending|done|not_required",
    "pr_strategy": "pending|done|not_required",
    "risk_review": "pending|done|not_required",
    "rollback_plan": "pending|done|not_required",
    "cross_delivery_dependencies": "pending|done|not_required"
  },
  "tasks": {
    "TASK-001": {
      "status": "pending|ready|blocked|in_progress|done|reviewing|changes_requested",
      "contains_breaking_change": false,
      "task_issue": null
    }
  },
  "prs": {
    "PR-001": {
      "title": "<título>",
      "tasks": [],
      "status": "planned|open|reviewing|approved|merged|closed",
      "human_review_required": true,
      "merge_order_position": null,
      "ai_review_mode": null,
      "independence_evidence": null
    }
  },
  "verification_baseline": {
    "command": null,
    "captured_at": null,
    "failing_tests": []
  },
  "regressions_detected": [],
  "cross_delivery_dependencies": { "depends_on": [], "conflicts_with": [] },
  "risks": [],
  "rollback_required": false,
  "rollback_validated": false,
  "follow_ups": {
    "FU-001": {
      "title": "<título>",
      "priority": "low|medium|high|critical",
      "status": "open|tracked|done|cancelled",
      "required_before_closeout": true,
      "backlog_ref": null,
      "source": null
    }
  },
  "artifact_retention": {
    "strategy": "pending|delete_transient_artifacts|archive_closeout_only|keep_active",
    "closeout_summary_path": null,
    "audit_record_path": null,
    "transient_artifacts_removed": false,
    "durable_knowledge_updated": []
  },
  "decisions": [],
  "final_status": null,
  "next_action": "<próxima ação executável>"
}
```

**Tipos que o esqueleto não mostra**, porque o campo carrega o vocabulário no lugar do
valor:

- `level` é **INTEIRO**: `3`, nunca `"3"` e nunca o placeholder `"1|2|3|4|5"`;
- `status`, `risk`, `tasks.*.status`, `human_checkpoints.*.status`, `prs.*.status`,
  `follow_ups.*.status`, `follow_ups.*.priority` e `artifact_retention.strategy` são
  **STRING**, com **um** valor do enum;
- `human_checkpoints.*.gate` é **STRING** (`"1"`), e não inteiro;
- o `|` do esqueleto é o **separador do vocabulário**, nunca parte do valor;
- booleano é `true` ou `false` JSON: `0`, `1`, `"true"`, `"false"`, `"no"` e `null` não
  satisfazem gate nem o dispensam.

Formato de entrada de `transitions`: `{"from": "NEW", "to": "DISCOVERY", "at": "<ISO 8601 UTC>"}`.
Formato de entrada de `usage_log`: `{"stage": "<etapa>", "model": "<id do modelo>", "tokens_in": 0, "tokens_out": 0, "at": "<ISO 8601 UTC>", "source": "<quem reportou>"}`.
Formato de entrada de `regressions_detected`: `{"test": "<nome>", "type": "contract_change|semantic_change|flaky|preexisting", "resolution": "fixed|accepted_as_breaking|reverted"}`.

### O que o estado NÃO guarda, e onde está

Não copie para o estado o que já mora em outro lugar:

| Fato | Onde mora |
|---|---|
| objetivo da task | coluna `Objetivo` da linha de `## Fatias` |
| requisitos que a task fecha | coluna `REQ` da linha |
| dependência entre tasks | coluna `Depende de` da linha |
| prontidão (Definition of Ready) | a linha completa, e `status` em `ready` ou além |
| orçamento de diff, planejado e real | `.ai/agent/level-policy.md` e a seção `## Verificação — <TASK>` |
| achados incidentais | subseção `Achados incidentais` da verificação, ou um follow-up |
| PR de cada task | `prs.*.tasks` |
| implementação feita | o commit da fatia |

### Commit é fato, nota é intenção

Termine cada fatia num commit cuja mensagem traga, em linhas próprias e em qualquer
parágrafo:

```text
Delivery: FEATURE-001
Task: TASK-001
Req: REQ-001, REQ-002
```

`Req:` lista os REQ da coluna `REQ` da linha que o commit fecha. **Quando o estado e o git
discordam, vale o commit**: corrija o estado a partir dele.

### `final_status`

Deixe `null` enquanto a entrega está aberta. Ao fechar, escreva um valor do enum
`delivery_final_status` de `.ai/agent/registry.md#delivery_final_status`. Com follow-up
`required_before_closeout: true` em `open`, escreva `blocked_by_required_follow_up`, nunca
`closed`.

### `artifacts{}`

A skill que produz o artefato escreve `done`; `not_required` registra o artefato
deliberadamente não gerado (`.ai/skills/artifact-selection.md`). Só duas chaves são lidas
por gate: `context_discovery` (guard `DISCOVERY -> CLASSIFIED`) e `spec` (guard
`PLANNING -> WAITING_HUMAN_CHECKPOINT`, com `spec.md` em disco). Nas outras onze o gate é o
booleano par em `planning{}`: escreva os dois.

### `planning{}`

| Campo | Quem escreve |
|---|---|
| `clarification_done` | `.ai/skills/delivery-clarification.md` |
| `has_contract_change` | `.ai/skills/contract-check.md` |
| `has_schema_change` | `.ai/skills/change-classification.md` |
| `has_new_dependency` | `.ai/skills/change-classification.md` |
| `writes_third_party` | `.ai/skills/change-classification.md` |
| `contract_check_done` | `.ai/skills/contract-check.md` |
| `gate1_approved` | `.ai/skills/human-checkpoint.md`, e **só ela**, ao aprovar o checkpoint do Gate 1 |
| `spec_review_done` | `.ai/skills/spec-review-lens.md` |
| `design_doc_done` | o modo Planner, na etapa de design do Level 4 (`.ai/templates/planning.md`), na mesma escrita de estado — **limite declarado:** nenhuma skill o escreve |
| `delivery_map_done` | `.ai/skills/delivery-map.md` |
| `pr_strategy_done` | `.ai/skills/pr-strategy.md` |
| `risk_review_done` | `.ai/skills/risk-review.md` |
| `is_operational` | `.ai/skills/change-classification.md`, na escalada por operação |
| `rollback_plan_done` | `.ai/skills/rollback-plan.md` |

- Ausência conta como `false`: só `true` booleano satisfaz gate.
- Em `has_contract_change`, `has_schema_change`, `has_new_dependency` e
  `writes_third_party`, só `false` booleano dispensa a lente de spec; ausência, `null` e
  `"false"` contam como porta aberta.
- `gate1_approved: true` exige checkpoint de Gate 1 aprovado e com citação literal.

### `human_checkpoints{}`

Um objeto por checkpoint, com a chave no esquema `CHK-NNN` do registry. Quem escreve todos
os campos é `.ai/skills/human-checkpoint.md`:

| Campo | Quando |
|---|---|
| `obrigatorio`, `gate`, `title` | na abertura; `gate` a partir de `.ai/agent/human-gates.md` |
| `status` | na abertura (`pending`) e na resposta |
| `decision_quote` | na resposta, **transcrevendo** o que o humano escreveu |
| `decision_ref` | quando há âncora externa |
| `decision` | quando havia opções nomeadas |

- `obrigatorio` tem default `true`: dispense só com `false` booleano e explícito.
- Entrega com `planning.has_contract_change = true` e status pós-`PLANNING` declara pelo
  menos um checkpoint; omitir o bloco não dispensa o gate.
- `title` e `decision` não têm regra que os leia: preenchê-los não satisfaz gate.

### `prs{}`

Um objeto por PR da entrega, com a chave no esquema `PR-NNN` do registry.

| Campo | Quem escreve |
|---|---|
| `status` | `.ai/skills/pr-preparation.md` e `.ai/skills/pr-review.md` |
| `tasks` | `.ai/skills/pr-preparation.md` — é o único lugar da relação task → PR |
| `ai_review_mode` | `.ai/skills/ai-review.md`, e **só ela** |
| `independence_evidence` | `.ai/skills/ai-review.md`, quando o modo é `independent` |
| `human_review_required` | `.ai/skills/pr-preparation.md` |
| `title` | a skill de preparação |
| `merge_order_position` | a skill de preparação, quando há mais de um PR |

- `independent` **sem** `independence_evidence` é erro; `self_reviewed` é aviso em todo
  nível.
- As regras de AI Review disparam pela fase da **entrega** (`REVIEWING_PR` e além), nunca
  pelo `status` do PR.
- Entrega Level 2 em diante em fase de PR declara pelo menos um PR; omitir o bloco não
  isenta (`state-pr-reference`).
- `title` e `merge_order_position` não têm regra que os leia: preenchê-los não satisfaz
  gate.

### `verification_baseline{}`

`.ai/skills/verification.md`, passo 0, grava `command`, `captured_at` e `failing_tests` na
árvore limpa, **antes da primeira task**. `failing_tests` é **lista**, nunca número, string
ou objeto. Sem baseline capturado, nenhuma falha é pré-existente.

### `regressions_detected[]`

Lista de entradas, cada uma no formato declarado abaixo do esqueleto.

| Campo da entrada | Vocabulário |
|---|---|
| `test` | o nome do teste, como a execução o imprimiu |
| `type` | `contract_change` · `semantic_change` · `flaky` · `preexisting` |
| `resolution` | `fixed` · `accepted_as_breaking` · `reverted` |

`type: preexisting` só vale para teste presente em `verification_baseline.failing_tests`.
Valor fora do vocabulário é achado — `pre-existing` com hífen inclusive.

### `tasks{}`

Um objeto por task, com a chave no esquema `TASK-NNN` do registry e a mesma chave da linha
de fatia.

| Campo | Quem escreve |
|---|---|
| `status` | `.ai/skills/task-slicing.md` (`ready`) e `.ai/skills/scoped-implementation.md` (`in_progress`, e `done` só depois do commit da fatia) |
| `contains_breaking_change` | `.ai/skills/breaking-change-detection.md` |
| `task_issue` | `.ai/skills/task-slicing.md`, em entrega multi-dev |

- `contains_breaking_change: true` exige o contract-check com a tabela de consumers
  preenchida **e** o comando de busca declarado.
- `task_issue` aponta a issue cujo assignee é o claim; nunca escreva nome de pessoa no
  arquivo. Uma task com `task_issue` preenchido obriga as demais a tê-lo (ver
  `limite_declarado_task_issue_gatilho` em `.ai/lint/rules.yaml`).

### `cross_delivery_dependencies{}`

`.ai/skills/cross-delivery-dependency.md` escreve `depends_on` e `conflicts_with`. As duas
listas **não têm regra que as leia**: `cross-delivery-conflict` compara os arquivos
permitidos das tabelas de fatias das entregas abertas. Preenchê-las não silencia o achado;
deixá-las vazias não o cria.

### `risks[]`, `rollback_required` e `rollback_validated`

| Campo | Quem escreve |
|---|---|
| `risks` | `.ai/skills/risk-review.md` e `.ai/skills/delivery-map.md`, um `RISK-NNN` por risco |
| `rollback_required` | `.ai/skills/rollback-plan.md` |
| `rollback_validated` | `.ai/skills/rollback-plan.md`, **depois** de exercitar o rollback |

- `risks[]` e `rollback_required` **não têm regra que os leia**. A obrigatoriedade do plano
  vem de `planning.is_operational` no Level 4 e do próprio nível no Level 5.
- `is_operational: true` numa entrega que permanece Level 3 exige a premissa registrada em
  `assumptions`.
- `rollback_validated: true` exige, no `safety.md` em disco (ou no legado
  `rollback-plan.md`), a seção "Validação do rollback" com os **quatro** campos preenchidos
  — como foi exercitado, quando, resultado e quem executou — e sem os `<…>` do template.

### `follow_ups{}`

Um objeto por follow-up, com a chave no esquema `FU-NNN` do registry.

| Campo | Quem escreve |
|---|---|
| `status`, `required_before_closeout`, `backlog_ref` | `.ai/skills/artifact-retention.md`, no closeout; `backlog_ref` quando o follow-up é rastreado fora |
| `priority`, `title`, `source` | quem levanta o follow-up (a revisão, o checkpoint, o relatório) |

- `source` registra a origem da obrigatoriedade: `approve_with_required_follow_up` da
  revisão de PR (`.ai/agent/registry.md#pr_review_decision`), aprovação condicional
  de checkpoint ou achado incidental do relatório de task.
- `required_before_closeout` tem default `true`: dispense só com `false` booleano e
  explícito.
- Status fora do enum conta como `open`: só `tracked`, `done` e `cancelled` tiram o
  follow-up da dívida aberta.
- `tracked` exige `backlog_ref` preenchido, sem placeholder, apontando issue existente (a
  camada 2b de `.ai/metrics/verify.sh` confere; sem `gh` ela se declara não executada).
- `priority`, `title` e `source` não têm regra que os leia.

### `artifact_retention{}`

`.ai/skills/artifact-retention.md` escreve o bloco inteiro, no closeout.

- Grave o registro de auditoria e preencha `audit_record_path` com caminho que existe em
  disco **antes** de escrever `transient_artifacts_removed: true`.
- `strategy`, `closeout_summary_path` e `durable_knowledge_updated` não têm regra que os
  leia; o conhecimento durável é cobrado no closeout em disco
  (`closeout-durable-knowledge`), onde `nenhum` é resposta válida.

### `decisions[]`

Liste os `DEC-NNN` que a entrega produziu, no formato `"DEC-001"`.
`.ai/skills/artifact-retention.md` copia a lista para o bloco `decisions` do
`_archive/<id>-audit.json` antes de remover o transitório. **Limite declarado:** nenhuma
regra confere que o `DEC-NNN` corresponde a um arquivo em `docs/decisions/` do repositório
filho.

## Regras de escrita do estado

1. Toda escrita atualiza `updated_at` (ISO 8601 UTC).
2. Antes de gravar, **validar que `updated_at` em disco bate com a última leitura**; se não
   bater, abortar e re-ler — outro agente modificou o estado (concorrência otimista).
3. Validar a pré-condição da transição antes de escrever `status`.
4. Toda escrita que muda `status` **appenda** `{from, to, at}` em `transitions` na **mesma**
   escrita. Mudança de status sem entrada correspondente é violação.
5. `transitions` é **append-only**: nunca editar nem remover entrada.
6. `usage_log` aceita somente números **reportados pelo harness**, com campo `source`.
   Token estimado ou inferido é fabricação — proibido. Sem dado, não registra.
7. Task só vai para `done` **depois** do commit da fatia, que nomeia a entrega, a task e os
   REQ que fecha. Commit é fato, nota é intenção.

Estas sete regras são idênticas às de `.ai/agent/state-machine.md#Regras de escrita do estado`: quem escreve o estado

lê um dos dois arquivos, nunca os dois.

## Lugar canônico

```text
.ai/deliveries/<delivery-id>/delivery-state.json
```

Grave o estado **só** nesse caminho. Estado em qualquer outro lugar — um nível mais fundo
(`.ai/deliveries/<id>/sub/delivery-state.json`) ou com extensão errada
(`delivery-state.md`) — é achado de `state-canonical-location`. Diretório com prefixo `_`
(por exemplo `.ai/deliveries/_archive/`) **não é entrega**.

## Quem escreve, e por que isso importa

Quem escreve este arquivo é o agente que é **avaliado por ele**, e o verificador o lê
assim:

- forma que o leitor não compreende é **erro**, nunca ausência de achado;
- campo ausente que dispensaria um gate conta como **presente e obrigatório**;
- valor fora do enum **não** concede a isenção que o valor canônico concederia;
- `status` e `level` são validados **antes** de qualquer isenção (`.ai/agent/registry.md#Classes de isenção de regra`).

## Quando o estado é obrigatório

Level 1 e Level 2: **opcional**. Level 3 e acima: **obrigatório**. Ver
`.ai/agent/level-policy.md`, que é a fonte única dos níveis.
