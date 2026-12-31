# Estado da entrega — documentação e esqueleto canônico

> **Nome do arquivo da instância: `delivery-state.json`**, dentro de
> `.ai/deliveries/<delivery-id>/` — por exemplo
> `.ai/deliveries/FEATURE-001/delivery-state.json`.
>
> Este arquivo é **documentação mais esqueleto**. A instância é **JSON**, nunca markdown:
> um `delivery-state.md` em diretório de entrega é achado de erro e bloqueia o
> instalador.

## Por que JSON

JSON tem **exatamente uma** forma de escrever cada construto, e `json.load` é stdlib,
exato e **já fail-closed**: entrada que ele não entende levanta exceção, nunca devolve
estrutura parcial em silêncio.

O fato empírico que decidiu o formato: na linhagem de origem deste framework, quatro
rodadas de verificação sobre um **parser YAML artesanal** acharam **9 → 8 → 8 → 28** vias
de evasão, e cada conserto abriu furo novo. Todas as 28 eram **sintáticas**, não
semânticas:

- aspas no valor;
- aspas na chave;
- mapa em *flow* (`{a: 1}`) em vez de bloco;
- sub-mapa aninhado;
- escalar em bloco (`|` e `>`);
- separador de documento (`---`);
- TAB em lugar de espaço;
- indentação inconsistente.

Trocar o formato removeu **292 linhas** de código de leitura e eliminou a **categoria
inteira**. Nenhuma dessas 28 vias existe em JSON, porque nenhuma delas é escrevível em
JSON.

A alternativa de instalar um parser de YAML foi rejeitada: trocaria correção de código por
problema de distribuição num framework que se instala **copiando arquivos**. Ver
`docs/decisions/DEC-003-estado-json-e-tolerancia.md` no repositório do framework.

## Esqueleto

O bloco abaixo é a **fonte única dos enums** dos campos que ele declara — `status`,
`tasks.*.status`, `human_checkpoints.*.status` e `artifacts.*`. O
verificador os extrai com `json.loads` e `split("|")`, **nunca** com regex e nunca com
parser escrito à mão.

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

**TIPOS QUE O ESQUELETO NÃO MOSTRA, porque o campo carrega o vocabulário no lugar do
valor** — e esta nota existe por medição, não por zelo: **cinco de cinco** execuções do
cenário `H-28` do harness escreveram `"level": "3"`, como **string**, porque é string o que
o esqueleto mostra naquele campo. O defeito era do template, não do modelo.

- `level` é **INTEIRO**: `3`, nunca `"3"`. Coerção não vale: a regra `state-level-valid`
  acusa a string, e o motivo é que `"3"` desliga as regras por nível em silêncio;
- `status`, `risk`, `tasks.*.status`, `human_checkpoints.*.status`, `prs.*.status`,
  `follow_ups.*.status`, `follow_ups.*.priority` e `artifact_retention.strategy` são
  **STRING**, com **um** valor do enum;
- `human_checkpoints.*.gate` é **STRING** (`"1"`), e não inteiro;
- o `|` do esqueleto é o **separador do vocabulário**, nunca parte do valor.

Formato de entrada de `transitions`: `{"from": "NEW", "to": "DISCOVERY", "at": "<ISO 8601 UTC>"}`.
Formato de entrada de `usage_log`: `{"stage": "<etapa>", "model": "<id do modelo>", "tokens_in": 0, "tokens_out": 0, "at": "<ISO 8601 UTC>", "source": "<quem reportou>"}`.
Formato de entrada de `regressions_detected`: `{"test": "<nome>", "type": "contract_change|semantic_change|flaky|preexisting", "resolution": "fixed|accepted_as_breaking|reverted"}`.

`level` e `status` aparecem acima como **placeholder de enum**, e é exatamente por isso que
existe a regra `state-level-valid`: uma instância que deixa `"1|2|3|4|5"` no campo desliga
**todas** as regras por nível em silêncio. Placeholder deixado no artefato é achado, não
valor.

### O que o estado NÃO guarda, e onde está

O estado guarda **só o que o git e os artefatos não sabem**: nível, gates, aprovações,
follow-ups e o `status` de cada task. Tudo o que a linha de fatia, a seção de verificação
ou o commit já dizem mora **lá**, num lugar só:

| Fato | Onde mora | Quem lê |
|---|---|---|
| objetivo da task | coluna `Objetivo` da linha de `## Fatias` | quem lê o plano |
| requisitos que a task fecha | coluna `REQ` da linha | `task-requirements-link` |
| dependência entre tasks | coluna `Depende de` da linha | `tasks-parallel-disjoint` e o guard `READY_FOR_IMPLEMENTATION -> IMPLEMENTING_TASK` |
| prontidão (Definition of Ready) | a linha completa, e `status` em `ready` ou além | `slice-row-exists` e as três `slice-*` de forma |
| orçamento de diff, planejado e real | `.ai/agent/level-policy.md` e a seção `## Verificação — <TASK>` | `report-diff-planned-vs-real` |
| achados incidentais | subseção `Achados incidentais` da verificação, ou um follow-up | quem fecha a entrega |
| PR de cada task | `prs.*.tasks` | o guard `PREPARING_PR -> REVIEWING_PR` |
| implementação feita | o commit da fatia | `slice-commit-evidence` |

### Commit é fato, nota é intenção

Cada fatia termina num commit cuja mensagem traz, em linhas próprias:

```text
Delivery: FEATURE-001
Task: TASK-001
Req: REQ-001, REQ-002
```

As linhas podem estar em qualquer parágrafo da mensagem: o squash leva as mensagens das
fatias para o corpo do commit final, e elas continuam legíveis lá. `Req:` lista os REQ da
coluna `REQ` da linha que o commit fecha.

**Quando o estado e o git discordam, vale o commit.** Task em `done` sem commit que a
nomeie é nota sem fato; task em `pending` com commit que a nomeia é estado atrasado, e é o
estado que se corrige. Quem confronta os dois é a camada 4 de `.ai/metrics/verify.sh`
(regra `slice-commit-evidence`), em aviso: ela lê o histórico do repositório, que rebase e
squash sem as linhas podem apagar.

### O que NÃO está no esqueleto, e por quê

**Esta lista está VAZIA nesta versão.** `follow_ups{}` e `artifact_retention{}` eram os
dois últimos campos previstos e ausentes; os dois **nasceram nesta versão**, junto com as
regras que os leem — `state-closed-followup`, `followup-tracked-ref`,
`backlog-ref-verifiable` e `retention-order`. `decisions[]` nasceu com eles, e o seu leitor
é o registro de auditoria (ver abaixo). `cross_delivery_dependencies{}` saiu desta lista na
versão anterior, pela mesma razão.

**Campo no schema sem regra que o leia é campo que o agente preenche sem consequência** —
e vira mutante vivo por construção no dia em que a regra chegar. Não acrescente campo
"para já ficar lá".

Consequência direta para os enums: o esqueleto é fonte única dos enums **dos campos que
declara**, e nesta versão ele passou a declarar três a mais — `follow_ups.*.status`,
`follow_ups.*.priority` e `artifact_retention.strategy`. Cada um chegou **junto com o seu
campo**: até esta versão nenhum dos três existia em lugar nenhum, nem aqui, nem no
registry. O de `human_checkpoints.*.status` passou a existir na `v0.6.0` e o de
`prs.*.status` na `v0.7.0`, sempre pelo mesmo motivo.

### `final_status`

O esqueleto declara `final_status: null`, que é o valor da entrega **aberta**. O vocabulário
dos valores de fechamento é propriedade do **registry**
(`.ai/agent/registry.md`, enum `delivery_final_status`), porque é lá que mora a regra de
tolerância que depende dele. Valor fora desse enum é achado **e não concede isenção
nenhuma**.

**O enum cresceu nesta versão, e cresceu em dois valores**, os dois vindos do closeout:
`closed_with_required_follow_up_tracked` e `blocked_by_required_follow_up`. O primeiro é
membro da família `closed*` — a verificação daquela família é **por prefixo**, exatamente
para que um membro novo não exija reescrever a regra. O segundo **não** é fechamento: é a
entrega parada esperando que a dívida obrigatória ganhe âncora externa.

`closed` com follow-up `required_before_closeout: true` em `open` é achado de
`state-closed-followup`. **Entrega que fecha com dívida obrigatória aberta fecha mentindo**,
e o valor que ela deveria ter escrito é `blocked_by_required_follow_up`.

### `artifacts{}` — quem lê cada chave, e as ONZE que ninguém lê

A regra deste schema é que **campo sem regra que o leia é campo que o agente preenche sem
consequência**. **Onze** das treze chaves de `artifacts` estão hoje nessa situação, e isso
está declarado aqui em vez de escondido:

| Chave | Quem a lê |
|---|---|
| `context_discovery` | guard `DISCOVERY -> CLASSIFIED` |
| `spec` | guard `PLANNING -> WAITING_HUMAN_CHECKPOINT` (exige `done` **e** `spec.md` em disco) |
| `classification` | **ninguém** |
| `clarification` | **ninguém** — o guard lê `planning.clarification_done`, que é o booleano |
| `contract_check` | **ninguém** — o guard lê `planning.contract_check_done` |
| `task_slicing` | **ninguém** |
| `spec_review` | **ninguém** — a regra lê `planning.spec_review_done` |
| `design_doc` | **ninguém** — a regra lê `planning.design_doc_done` |
| `delivery_map` | **ninguém** — a regra lê `planning.delivery_map_done` |
| `pr_strategy` | **ninguém** — a regra lê `planning.pr_strategy_done` |
| `risk_review` | **ninguém** — a regra lê `planning.risk_review_done` |
| `rollback_plan` | **ninguém** — a regra lê `planning.rollback_plan_done` |
| `cross_delivery_dependencies` | **ninguém** — a regra lê o bloco `cross_delivery_dependencies{}` e os arquivos permitidos das outras entregas abertas |

As onze sem leitor existem porque as skills de planejamento as **escrevem**, e porque a
situação de cada artefato é o que torna auditável a lista do que foi deliberadamente **não
gerado** (`.ai/skills/artifact-selection.md`): `not_required` é a forma como essa decisão
sobrevive à sessão.

**Consequência aceita:** escrever `done` em qualquer uma das onze não satisfaz gate
nenhum, e escrever `pending` não bloqueia nada. O par booleano em `planning{}` é o que os
guards e as regras leem, e é ele que tem regra. Quando uma dessas chaves ganhar gate, ela
ganha **junto** a regra que a lê — não antes.

**A divisão é deliberada, e é a mesma de sempre: a SITUAÇÃO do artefato é documentação, o
BOOLEANO é gate.** Dar gate às duas metades produziria duas travas sobre o mesmo fato, em
dois campos que o avaliado escreve — e a trava mais perigosa é a que existe em dois lugares
e concorda em nenhum.

### `planning{}`

**Catorze** booleanos, e **nenhum deles aceita coerção**:

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `clarification_done` | `.ai/skills/delivery-clarification.md` | guard `PLANNING -> TASKING` |
| `has_contract_change` | `.ai/skills/contract-check.md` | `planning-contract-gate` e os guards de saída de `PLANNING` |
| `has_schema_change` | `.ai/skills/change-classification.md` | `spec-lens-before-gate1` |
| `has_new_dependency` | `.ai/skills/change-classification.md` | `spec-lens-before-gate1` |
| `writes_third_party` | `.ai/skills/change-classification.md` | `spec-lens-before-gate1` |
| `contract_check_done` | `.ai/skills/contract-check.md` | `planning-contract-gate` e os guards de saída de `PLANNING` |
| `gate1_approved` | `.ai/skills/human-checkpoint.md`, e **só ela** | `planning-contract-gate`, `gate1-written-by-checkpoint` e o guard `PLANNING -> TASKING` |
| `spec_review_done` | `.ai/skills/spec-review-lens.md` | `spec-lens-before-gate1` |
| `design_doc_done` | **nenhuma skill desta versão** — ver o limite declarado abaixo | `l4-planning-artifacts` |
| `delivery_map_done` | `.ai/skills/delivery-map.md` | `l4-planning-artifacts` |
| `pr_strategy_done` | `.ai/skills/pr-strategy.md` | `l4-planning-artifacts` |
| `risk_review_done` | `.ai/skills/risk-review.md` | `l5-risk-review` |
| `is_operational` | `.ai/skills/change-classification.md`, na escalada por operação | `l4-rollback-when-operational` e `escalation-operational` |
| `rollback_plan_done` | `.ai/skills/rollback-plan.md` | `l4-rollback-when-operational` |

**Limite declarado: `design_doc_done` tem regra que o lê e NENHUMA skill que o escreva.**
O template existe (`.ai/templates/planning.md`, seções `Abordagem escolhida`,
`Alternativas descartadas`, `Fluxo` e `Observabilidade`) e a etapa de design está na ordem do
fluxo Level 4 (`.ai/agent/level-policy.md`), mas esta versão do framework **não** traz uma
skill de design doc: quem aplica o template é o modo Planner, na etapa de design, e o campo
é gravado na mesma escrita de estado. A consequência é que o campo é o único dos catorze cujo
escritor **não é nomeável por caminho de arquivo** — e isso está declarado aqui em vez de
preenchido com um ponteiro para arquivo que não existe, que é a classe de defeito que
sobrevive a releases porque nada checa links.

**Ausência conta como `false`.** `0`, `1`, `"true"`, `"false"` e `"no"` **não** satisfazem
nenhum gate: só `true` booleano satisfaz. A razão é a de sempre neste schema — quem escreve
estes campos é o agente que é avaliado por eles, e coerção de tipo é a conveniência que abre
a via de evasão.

**As quatro portas de mão única são a exceção, e na direção que fecha:** em
`has_contract_change`, `has_schema_change`, `has_new_dependency` e `writes_third_party`, só o
booleano `false` dispensa a lente de spec. Ausência, `null` e `"false"` contam como porta
aberta, porque aqui o campo ausente é o que dispensaria o gate.

**`gate1_approved` ganhou quem o escreve nesta versão, e é UM lugar só:**
`.ai/skills/human-checkpoint.md`, quando o checkpoint do Gate 1 é aprovado. Até a versão
anterior o campo existia no schema e no guard sem ninguém que o escrevesse, e uma entrega
Level 3 com mudança de contrato **não saía de `PLANNING`** — deliberadamente. Agora ela sai,
e sai por **um** caminho: o checkpoint registrado com a citação literal de quem aprovou.

`gate1_approved: true` **sem** checkpoint de Gate 1 aprovado e com citação é achado de
`gate1-written-by-checkpoint`. O campo deixou de ser intransponível e **não** virou campo
livre.

### `human_checkpoints{}`

Um objeto por checkpoint, com a chave no esquema `CHK-NNN` do registry.

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `status` | `.ai/skills/human-checkpoint.md` | `checkpoint-status-enum`, `checkpoint-required-approved`, `checkpoint-decision-quote`, `checkpoint-decision-ref`, `gate1-written-by-checkpoint` |
| `obrigatorio` | a skill, no passo de abertura | `checkpoint-required-approved` e `waiting-room-transition` |
| `gate` | a skill, a partir de `.ai/agent/human-gates.md` | `gate1-written-by-checkpoint` |
| `decision_quote` | a skill, **transcrevendo** a resposta | `checkpoint-decision-quote`, `checkpoint-quote-paraphrase`, `gate1-written-by-checkpoint` |
| `decision_ref` | a skill, quando há âncora externa | `checkpoint-decision-ref` |
| `title` | a skill | **ninguém** |
| `decision` | a skill, quando havia opções nomeadas | **ninguém** |

**`obrigatorio` é booleano com default `true`.** **Checkpoint sem o campo conta como
obrigatório**, e dispensar exige `obrigatorio: false` **booleano e explícito**: `0`,
`"false"`, `"no"` e `null` **não** dispensam — são valores presentes, de tipo errado, e
coerção não dispensa gate.

**Omitir o bloco `human_checkpoints` inteiro não dispensa o gate.** Entrega com
`planning.has_contract_change = true` e status pós-`PLANNING` precisa de pelo menos um
checkpoint declarado, e ausência de bloco conta como ausência de checkpoint, nunca como
"não era necessário".

**Consequência aceita e declarada:** `title` e `decision` não têm regra que os leia.
`title` existe para quem **lê** o estado, e `decision` registra a opção escolhida entre as
opções nomeadas — o que o verificador cobra é a **citação literal**, porque é ela que
carrega a condicional quando houver. Preenchê-los não satisfaz gate nenhum.

**A evidência tem três camadas e um teto.** `status: approved` é auto-atestável;
`decision_quote` reduz a autoatestação sem eliminá-la; `decision_ref` é o que torna a
aprovação verificável por terceiro. Ver `.ai/skills/human-checkpoint.md`, seção "A
hierarquia de evidência, e o teto dela".

### `prs{}`

Um objeto por PR da entrega, com a chave no esquema `PR-NNN` do registry. Nasceu **nesta
versão**, junto com as regras que o leem.

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `status` | `.ai/skills/pr-preparation.md` e `.ai/skills/pr-review.md` | `pr-status-enum` |
| `tasks` | `.ai/skills/pr-preparation.md` | guard `PREPARING_PR -> REVIEWING_PR` — é o único lugar da relação task → PR |
| `ai_review_mode` | `.ai/skills/ai-review.md`, e **só ela** | `ai-review-mode-required`, `ai-review-independence-evidence`, `ai-review-self-reviewed-warning` |
| `independence_evidence` | `.ai/skills/ai-review.md`, quando o modo é `independent` | `ai-review-independence-evidence` |
| `human_review_required` | `.ai/skills/pr-preparation.md` | guard `WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED` |
| `title` | a skill de preparação | **ninguém** |
| `merge_order_position` | a skill de preparação, quando há mais de um PR | **ninguém** nesta versão — a estratégia de PR é de fase posterior |

**O gatilho das regras de AI Review é a fase da ENTREGA, nunca o `status` do PR.** Na
linhagem de origem a regra olhava `prs.*.status`, e o valor `"open"` — **valor canônico do
próprio template** — isentava o PR do AI Review. Quando o gatilho de uma regra é um campo
que o avaliado escolhe, ele escolhe o valor que isenta. O gatilho aqui é o `status` da
entrega: `REVIEWING_PR`, `WAITING_HUMAN_REVIEW`, `MERGED_OR_ACCEPTED` e além.

**Omitir o bloco `prs` inteiro não isenta.** Entrega Level 4 ou 5 em fase de PR precisa de
pelo menos um PR declarado: sem o bloco, as regras que o percorrem passariam **caladas**,
que é a forma mais barata de todas elas deixarem de valer.

**A assimetria de `ai_review_mode` é deliberada, e é a correção central desta versão.**
`independent` **sem** `independence_evidence` é **erro**; `self_reviewed` é **aviso**,
sempre, em toda ocorrência, inclusive em Level 1 e 2. Na origem era o contrário:
`self_reviewed` emitia aviso e `independent` não emitia nada — **o modo honesto custava
mais que o modo falso**, e o campo passou a medir coragem em vez de independência. Ver
`docs/decisions/DEC-006-autor-nao-e-revisor.md` no repositório do framework.

**Consequência aceita e declarada:** `title` e `merge_order_position` não têm regra que os
leia. Preenchê-los não satisfaz gate nenhum.

### `verification_baseline{}`

A lista de testes que **já falhavam** na árvore limpa, capturada **antes da primeira
task**. Nesta versão ela deixou de ser prosa no relatório e passou a ser dado estruturado.

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `command` | `.ai/skills/verification.md`, passo 0 | `baseline-before-first-task` |
| `captured_at` | `.ai/skills/verification.md`, passo 0 | `baseline-before-first-task` |
| `failing_tests` | `.ai/skills/verification.md`, passo 0 | `regression-against-baseline` |

**Sem baseline capturado, nenhuma falha pode ser classificada como pré-existente.** "Já
estava falhando" sem a lista capturada antes é opinião do avaliado sobre si mesmo, e
relabelar regressão como pré-existente passava em todos os gates e levava direto a
`PREPARING_PR`.

`failing_tests` é **lista**. Número, string ou objeto no campo é achado de **forma**
(`state-form-comprehensible`, integridade) e **não** pode levantar exceção: na origem,
`"failing_tests": 42` levantava `TypeError` e **descartava todos os achados já
acumulados** — fail-closed no exit code, zero linhas impressas, e com duas entregas no
repositório a outra perdia o diagnóstico dela.

### `regressions_detected[]`

Lista de entradas, cada uma no formato declarado abaixo do esqueleto.

| Campo da entrada | Vocabulário |
|---|---|
| `test` | o nome do teste, como a execução o imprimiu |
| `type` | `contract_change` · `semantic_change` · `flaky` · `preexisting` |
| `resolution` | `fixed` · `accepted_as_breaking` · `reverted` |

**`type: preexisting` só vale para teste presente em `verification_baseline.failing_tests`.**
É a única classificação que depende de dado capturado antes, e é exatamente a que o agente
tem incentivo para escolher. Regra: `regression-against-baseline`.

**Valor fora do vocabulário de `type` é achado**, nunca "tipo desconhecido": escrever
`pre-existing` com hífen não pode ser a via que escapa da comparação com o baseline.

### `tasks{}`

Um objeto por task, com a chave no esquema `TASK-NNN` do registry e a mesma chave da linha
de fatia. São **três** campos, todos coisas que o git não sabe.

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `status` | `.ai/skills/task-slicing.md` (`ready`) e `.ai/skills/scoped-implementation.md` (`in_progress`, e `done` só depois do commit da fatia) | `task-status-enum`, `slice-row-exists`, `baseline-before-first-task`, `slice-commit-evidence` |
| `contains_breaking_change` | `.ai/skills/breaking-change-detection.md` | `breaking-consumers-evidence` |
| `task_issue` | `.ai/skills/task-slicing.md`, em entrega multi-dev | `task-issue-multidev` |

**`contains_breaking_change: true` exige o contract-check com a tabela de consumers
preenchida E o comando de busca declarado.** A razão é a mesma do baseline: declarar que a
mudança quebra alguém é afirmação forte, e o que a sustenta é a **busca executada**, não a
memória de quem escreveu o diff. O caso mais perigoso é a **mudança de semântica sem
mudança de assinatura** — uma função que passa a devolver `false` onde devolvia `true` não
quebra compilação e quebra comportamento.

**`task_issue` é o claim, e o claim é o assignee da issue — nunca um nome escrito em
arquivo.** Nome em arquivo é claim que duas sessões escrevem ao mesmo tempo sem conflito de
merge visível; assignee de issue é estado que mora **fora** do repositório e tem um dono só.

**Limite declarado: "mais de um responsável" NÃO é legível no estado.** Não existe campo
que diga quantas pessoas trabalham na entrega, e inventar um aqui seria campo sem regra que
o leia. O gatilho verificável é outro: **uma** task com `task_issue` preenchido declara o
esquema de claim por issue, e aí as **demais** tasks sem o campo são tasks cujo claim não
mora em lugar nenhum. Ver `limite_declarado_task_issue_gatilho` em
`.ai/lint/rules.yaml`.

### `cross_delivery_dependencies{}`

As duas listas de relação com **outras entregas abertas**. Nasceu nesta versão, junto com a
regra que a lê.

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `depends_on` | `.ai/skills/cross-delivery-dependency.md` | **ninguém** — ver abaixo |
| `conflicts_with` | `.ai/skills/cross-delivery-dependency.md` | **ninguém** — ver abaixo |

**O que tem regra é o FATO, não a declaração.** `cross-delivery-conflict` compara os
**arquivos permitidos** declarados nas tabelas de fatias de todas as entregas **abertas** e acusa
o arquivo disputado **nas duas**. As duas listas deste bloco são o registro da análise, e
preenchê-las não silencia o achado — nem deixar de preenchê-las o cria.

A inversão é deliberada: uma regra que lesse `conflicts_with` cobraria do avaliado a
declaração do próprio conflito, que é precisamente a declaração que ele tem incentivo para
não escrever. Entrega `closed`/`frozen` e diretório com prefixo `_` ficam fora da
comparação — entrega parada não disputa arquivo com ninguém.

### `risks[]`, `rollback_required` e `rollback_validated`

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `risks` | `.ai/skills/risk-review.md` e `.ai/skills/delivery-map.md` | **ninguém** |
| `rollback_required` | `.ai/skills/rollback-plan.md` | **ninguém** |
| `rollback_validated` | `.ai/skills/rollback-plan.md`, **depois** de exercitar o rollback | `rollback-validated-evidence` |

**Dois dos três não têm leitor, e está declarado.** `risks[]` existe para que o risco
identificado no design e na revisão de risco sobreviva à sessão com um `RISK-NNN` citável;
`rollback_required` existe para que a decisão "esta entrega precisa de rollback" fique
escrita. Nenhum dos dois satisfaz gate: o que **governa** a obrigatoriedade do plano em
Level 4 é `planning.is_operational`, lido por `l4-rollback-when-operational`, e em Level 5
o plano é obrigatório pelo próprio nível.

A escolha de ter `rollback_required` sem leitor em vez de dar-lhe gate é a mesma de
`artifacts{}`: dois campos governando o mesmo fato produziriam duas travas que concordam
em nenhum lugar, e a segunda delas seria satisfeita por um booleano que o avaliado escreve
sobre a própria entrega. `is_operational` tem o mesmo problema de origem — também é escrito
pelo avaliado — e é por isso que ele não anda sozinho: `escalation-operational` acusa a
entrega que declara `is_operational: true` e **permanece** Level 3 sem a premissa
registrada em `assumptions`.

**`rollback_validated: true` é o campo mais perigoso dos três**, e é o único com regra.
Rollback não exercitado é **intenção**, e marcar o campo sem ter exercitado é fabricação do
tipo que este framework existe para não aceitar. A regra `rollback-validated-evidence`
exige, no `safety.md` em disco (ou no legado `rollback-plan.md`), a seção
"Validação do rollback" com os **quatro**
campos preenchidos — como foi exercitado, quando, resultado e quem executou — e **sem** os
`<…>` do template. Seção presente com placeholder é achado: é a forma de preenchimento que
tem a aparência do campo cheio.

### `follow_ups{}`

Um objeto por follow-up, com a chave no esquema `FU-NNN` do registry. Nasceu **nesta
versão**, junto com as quatro regras que o leem.

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `status` | `.ai/skills/artifact-retention.md`, no closeout | `state-closed-followup`, `followup-tracked-ref` |
| `required_before_closeout` | `.ai/skills/artifact-retention.md` | `state-closed-followup`, `backlog-ref-verifiable` |
| `backlog_ref` | `.ai/skills/artifact-retention.md`, quando o follow-up é rastreado fora | `followup-tracked-ref`, `backlog-ref-verifiable` |
| `priority` | quem levanta o follow-up | **ninguém** |
| `title` | quem levanta o follow-up | **ninguém** |
| `source` | quem levanta o follow-up (a revisão, o checkpoint, o relatório) | **ninguém** |

**Quem escreve o bloco é UM lugar só**, `.ai/skills/artifact-retention.md`, e a **origem**
da obrigatoriedade é outra coisa: a decisão `approve_with_required_follow_up` da revisão de
PR (`.ai/agent/registry.md`, enum `pr_review_decision`), uma aprovação condicional de
checkpoint, ou um achado incidental do relatório de task. A skill **registra** aquela
origem em `source`; ela não a decide.

**`required_before_closeout` é booleano com default `true`.** Follow-up **sem o campo conta
como obrigatório**, e dispensar exige `false` **booleano e explícito**: `0`, `"false"`,
`"no"` e `null` **não** dispensam. É a regra de sempre deste schema — campo ausente que
dispensaria um gate conta como presente e obrigatório.

**Status fora do enum conta como `open`.** `tracked`, `done` e `cancelled` são os únicos três
valores que tiram o follow-up da condição de dívida aberta; qualquer outra coisa — `"Open"`,
`"resolvido"`, `42`, `null` — é lida como **aberta**. Trocar a caixa de uma letra não pode
ser a via que fecha a entrega com dívida obrigatória em pé.

**`backlog_ref` é a âncora, e âncora que aponta para nada é pior que âncora ausente.** Um
follow-up `tracked` com `backlog_ref: "#42"` apontando para issue inexistente consome a
sensação de ter tratado o risco e não trata nada. Por isso há **duas** regras, e elas são
diferentes: `followup-tracked-ref` cobra o campo **preenchido e não placeholder** (offline),
e `backlog-ref-verifiable` cobra a **issue existente** — essa segunda tem executor próprio,
a camada 2b de `.ai/metrics/verify.sh`, e **sem `gh` ela se declara não executada** em vez
de passar calada.

**Consequência aceita e declarada:** `priority`, `title` e `source` não têm regra que os
leia. Eles existem para quem **lê** o estado e para o relatório de métricas; preenchê-los
não satisfaz gate nenhum.

### `artifact_retention{}`

A decisão de retenção da entrega, tomada no closeout. Nasceu **nesta versão**.

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `transient_artifacts_removed` | `.ai/skills/artifact-retention.md` | `retention-order` |
| `audit_record_path` | `.ai/skills/artifact-retention.md` | `retention-order` |
| `strategy` | `.ai/skills/artifact-retention.md` | **ninguém** |
| `closeout_summary_path` | `.ai/skills/artifact-retention.md` | **ninguém** |
| `durable_knowledge_updated` | `.ai/skills/artifact-retention.md` | **ninguém** |

**A regra de ORDEM é o que tem executor, e não a declaração da estratégia.**
`retention-order` acusa `transient_artifacts_removed: true` com `audit_record_path` vazio,
ou apontando caminho que **não existe em disco**. Nada é removido antes de o permanente
estar consolidado e o registro de auditoria **gravado**.

A inversão é deliberada, e é a mesma de `cross_delivery_dependencies{}`: uma regra que
lesse `strategy` cobraria do avaliado a **declaração** da própria escolha, que é a
declaração mais fácil de escrever. O que a regra cobra é o **fato** — o arquivo existindo
antes da remoção.

**Consequência aceita e declarada:** escrever `delete_transient_artifacts` em `strategy` não
satisfaz gate nenhum, e `durable_knowledge_updated` vazio não bloqueia nada. O conhecimento
durável é cobrado no **closeout em disco** (`closeout-durable-knowledge`), não aqui — e
`nenhum` é resposta válida lá.

### `decisions[]`

Lista dos `DEC-NNN` que a entrega produziu, no formato `"DEC-001"`. Nasceu **nesta versão**,
e o leitor dela é o **registro de auditoria**: `.ai/skills/artifact-retention.md` copia esta
lista para o bloco `decisions` do `_archive/<id>-audit.json` antes de remover o transitório.

A **forma** da lista é verificada por `state-form-comprehensible` (integridade, nunca
silencia) e a **forma do id** por `id-format`. O que **não** existe é regra que cobre a
correspondência entre um `DEC-NNN` desta lista e um arquivo em `docs/decisions/` do
repositório filho: o motor não conhece o layout de `docs/` do filho, e inventar o caminho
aqui produziria ponteiro que não resolve. O limite está dito em vez de fingido.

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

Estas sete regras são idênticas às de `.ai/agent/state-machine.md`, de propósito: quem
escreve o estado lê um dos dois arquivos, nunca os dois.

## Lugar canônico

```text
.ai/deliveries/<delivery-id>/delivery-state.json
```

**Exatamente um** caminho. Estado em qualquer outro lugar é achado da regra
`state-canonical-location`, que **nomeia o caminho encontrado** — inclusive estado um nível
mais fundo (`.ai/deliveries/<id>/sub/delivery-state.json`) e estado com extensão errada
(`delivery-state.md`).

Essa regra existe por um defeito medido: na origem, estado um nível mais fundo era
**invisível ao lint** enquanto o instalador **bloqueava** por ele — governança zero com
aparência de conformidade.

Exceção única: diretório com prefixo `_` (por exemplo `.ai/deliveries/_archive/`) **não é
entrega**. A convenção é uma só e vale nos dois lados, lint e instalador.

## Quem escreve, e por que isso importa

Quem escreve este arquivo é o agente que é **avaliado por ele**. Todo campo aqui é uma
declaração do avaliado sobre si mesmo. Daí as três consequências que governam o
verificador:

- forma que o leitor não compreende é **erro**, nunca ausência de achado;
- campo ausente que dispensaria um gate conta como **presente e obrigatório**;
- valor fora do enum **não** concede a isenção que o valor canônico concederia.

Na origem, trocar um único campo (`final_status: null` → `frozen`) silenciava **seis
travas** de uma vez, com o `status` ainda em `IMPLEMENTING_TASK`. É por isso que as regras
sobre este arquivo se dividem em duas classes de isenção — `progressao` e `integridade` — e
que `status` e `level` são validados **antes** de qualquer avaliação de isenção. Ver
`.ai/agent/registry.md`.

## Quando o estado é obrigatório

Level 1 e Level 2: **opcional**. Level 3 e acima: **obrigatório**. Ver
`.ai/agent/level-policy.md`, que é a fonte única dos níveis.
