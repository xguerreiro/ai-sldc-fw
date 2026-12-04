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
`tasks.*.status`, `artifacts.*` e `definition_of_ready`. O verificador os extrai com
`json.loads` e `split("|")`, **nunca** com regex e nunca com parser escrito à mão.

```json
{
  "schema_version": "1.0",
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
  "diff_budget": {
    "expected_files_per_task": null,
    "exceeded": false,
    "justification": null
  },
  "planning": {
    "clarification_done": false,
    "has_contract_change": false,
    "contract_check_done": false,
    "gate1_approved": false
  },
  "artifacts": {
    "context_discovery": "pending|done|not_required",
    "classification": "pending|done",
    "clarification": "pending|done|not_required",
    "contract_check": "pending|done|not_required",
    "spec": "pending|done|not_required",
    "task_slicing": "pending|done|not_required"
  },
  "tasks": {
    "TASK-001": {
      "title": "<título>",
      "status": "pending|ready|blocked|in_progress|done|reviewing|changes_requested",
      "blocked_by": [],
      "definition_of_ready": "pending|done",
      "requirements": [],
      "diff_budget_expected_files": null,
      "diff_budget_exceeded": false,
      "incidental_findings": [],
      "pr": null
    }
  },
  "final_status": null,
  "next_action": "<próxima ação executável>"
}
```

Formato de entrada de `transitions`: `{"from": "NEW", "to": "DISCOVERY", "at": "<ISO 8601 UTC>"}`.
Formato de entrada de `usage_log`: `{"stage": "<etapa>", "model": "<id do modelo>", "tokens_in": 0, "tokens_out": 0, "at": "<ISO 8601 UTC>", "source": "<quem reportou>"}`.

`level` e `status` aparecem acima como **placeholder de enum**, e é exatamente por isso que
existe a regra `state-level-valid`: uma instância que deixa `"1|2|3|4|5"` no campo desliga
**todas** as regras por nível em silêncio. Placeholder deixado no artefato é achado, não
valor.

### O que NÃO está no esqueleto, e por quê

`prs{}`, `human_checkpoints{}`, `follow_ups{}`, `verification_baseline{}`,
`regressions_detected[]`, `cross_delivery_dependencies{}` e `artifact_retention{}` **não**
existem nesta versão do schema. Cada um nasce na fase que cria a regra que o lê.

**Campo no schema sem regra que o leia é campo que o agente preenche sem consequência** —
e vira mutante vivo por construção no dia em que a regra chegar. Não acrescente campo
"para já ficar lá".

Consequência direta para os enums: o esqueleto é fonte única dos enums **dos campos que
declara**. Os enums de `prs.*.status`, `human_checkpoints.*.status` e
`follow_ups.*.status` chegam **junto com os seus campos**, na fase que os cria, e até lá
não existem em lugar nenhum — nem aqui, nem no registry.

### `final_status`

O esqueleto declara `final_status: null`, que é o valor da entrega **aberta**. O vocabulário
dos valores de fechamento é propriedade do **registry**
(`.ai/agent/registry.md`, enum `delivery_final_status`), porque é lá que mora a regra de
tolerância que depende dele. Valor fora desse enum é achado **e não concede isenção
nenhuma**.

### `artifacts{}` — quem lê cada chave, e as três que ninguém lê

A regra deste schema é que **campo sem regra que o leia é campo que o agente preenche sem
consequência**. Três chaves de `artifacts` estão hoje nessa situação, e isso está declarado
aqui em vez de escondido:

| Chave | Quem a lê |
|---|---|
| `context_discovery` | guard `DISCOVERY -> CLASSIFIED` |
| `spec` | guard `PLANNING -> WAITING_HUMAN_CHECKPOINT` (exige `done` **e** `spec.md` em disco) |
| `classification` | **ninguém** |
| `clarification` | **ninguém** — o guard lê `planning.clarification_done`, que é o booleano |
| `contract_check` | **ninguém** — o guard lê `planning.contract_check_done` |
| `task_slicing` | **ninguém** |

As quatro sem leitor existem porque as skills de planejamento as **escrevem**, e porque a
situação de cada artefato é o que torna auditável a lista do que foi deliberadamente **não
gerado** (`.ai/skills/artifact-selection.md`): `not_required` é a forma como essa decisão
sobrevive à sessão.

**Consequência aceita:** escrever `done` em qualquer uma das quatro não satisfaz gate
nenhum, e escrever `pending` não bloqueia nada. O par booleano em `planning{}` é o que os
guards leem, e é ele que tem regra. Quando uma dessas chaves ganhar gate, ela ganha
**junto** a regra que a lê — não antes.

### `planning{}`

Quatro booleanos, e **nenhum deles aceita coerção**:

| Campo | Quem escreve | Regra que o lê |
|---|---|---|
| `clarification_done` | `.ai/skills/delivery-clarification.md` | guard `PLANNING -> TASKING` |
| `has_contract_change` | `.ai/skills/contract-check.md` | `planning-contract-gate` e os guards de saída de `PLANNING` |
| `contract_check_done` | `.ai/skills/contract-check.md` | `planning-contract-gate` e os guards de saída de `PLANNING` |
| `gate1_approved` | **ninguém, nesta versão** | `planning-contract-gate` e o guard `PLANNING -> TASKING` |

**Ausência conta como `false`.** `0`, `1`, `"true"`, `"false"` e `"no"` **não** satisfazem
nenhum gate: só `true` booleano satisfaz. A razão é a de sempre neste schema — quem escreve
estes campos é o agente que é avaliado por eles, e coerção de tipo é a conveniência que abre
a via de evasão.

**`gate1_approved` existe no schema e no guard, e nada nesta versão o escreve.** É
deliberado: o mecanismo de checkpoint humano nasce numa fase posterior, e até lá uma entrega
Level 3 **com mudança de contrato não sai de `PLANNING`**. Isso não é lacuna a ser
contornada escrevendo `true` no campo — é o framework recusando-se a deixar passar o que
ainda não sabe aprovar.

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

Estas seis regras são idênticas às de `.ai/agent/state-machine.md`, de propósito: quem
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
