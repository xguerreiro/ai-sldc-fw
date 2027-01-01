# Registro de auditoria — documentação e esqueleto canônico

> **Nome do arquivo da instância: `<delivery-id>-audit.json`**, dentro de
> `.ai/deliveries/_archive/` — por exemplo
> `.ai/deliveries/_archive/FEATURE-001-audit.json`.
>
> Este arquivo é **documentação mais esqueleto**. A instância é **JSON**, nunca markdown.

## Por que JSON, e não YAML

Mesmo motivo do estado da entrega: é **dado estruturado escrito por máquina e lido por
verificador**. JSON tem exatamente uma forma de escrever cada construto, `json.load` é
stdlib e já é fail-closed, e nenhuma das 28 vias de evasão sintáticas que quatro rodadas
de verificação acharam num parser YAML artesanal é escrevível em JSON.

Ver `.ai/templates/delivery-state.md`, seção "Por que JSON".

## Esqueleto

```json
{
  "audit_schema_version": "1.1",
  "delivery_id": "FEATURE-001",
  "title": "<título>",
  "level": 3,
  "level_initial": 3,
  "level_final": 3,
  "reclassifications": [],
  "risk": "medium",
  "opened_at": "<ISO 8601 UTC>",
  "closed_at": "<ISO 8601 UTC>",
  "final_status": "closed|closed_with_required_follow_up_tracked",
  "transitions": [],
  "metrics": {
    "lead_time_total_hours": null,
    "lead_time_by_phase_hours": {},
    "human_wait_hours": null,
    "prs_total": null,
    "request_changes_total": null,
    "ci_green_first_try": null,
    "regressions_detected": null,
    "followups_required_created": null,
    "followups_required_closed": null,
    "tokens_by_model": {},
    "sources": {}
  },
  "decisions": [],
  "follow_ups": [],
  "durable_knowledge": [],
  "closeout_summary_path": null
}
```

## Regras do registro

### 1. Imutável depois de `closed_at`

Registro com `closed_at` preenchido **não é reescrito**. Correção de métrica é **novo
evento** no arquivo — uma entrada nova em `transitions` ou em `metrics.sources` dizendo o
que foi corrigido e por quê —, **nunca** a troca do valor antigo pelo novo.

A regra é `archive-immutable`, e o executor é a **camada 3** de `.ai/metrics/verify.sh`:
ele compara o instante do último commit que tocou o arquivo com o `closed_at` declarado
dentro dele. Commit posterior é achado.

Reescrever o número em vez de acrescentar o evento apaga o fato de que a medição mudou —
e o que faz um arquivo morto valer alguma coisa é precisamente ele não mudar.

### 2. Nenhum identificador de pessoa em `metrics`

Autor, revisor e aprovador **não entram** no bloco `metrics`. Eles existem no closeout e
no checkpoint, que são documentos de **entrega**; a métrica é de **processo**.

A regra é `audit-no-person`. Ver `docs/decisions/DEC-008-metrica-mede-entrega.md` no
repositório do framework: métrica nunca mede pessoa, e "anonimizada" não resolve nada
num time pequeno, onde a reidentificação é trivial.

### 3. `null` é valor válido e significa "sem fonte"

Campo que o coletor não conseguiu medir sai **`null`**. Nunca interpolado, nunca
estimado, nunca preenchido com um número plausível.

`null` **não** exige entrada em `sources`: não há fonte a declarar para medição que não
aconteceu. Número **preenchido** exige.

### 4. Nível inicial, final e cada reclassificação

Desde a versão `1.1` (`docs/decisions/DEC-014-regua-de-niveis-por-impacto.md`, S4):

- `level_initial` é o `nível na classificação` da seção `Reclassificação após a spec` do
  `planning.md`; no Level 1 e no Level 2, que não têm `planning.md`, é o `level` do estado;
- `level_final` é o `level` do estado no fechamento;
- `reclassifications` é uma lista de `{"from": N, "to": M, "reason": "<frase>"}`, uma por
  mudança de nível registrada. A da seção entra quando `decisão` é `sobe` ou `desce`, com o
  `motivo` dela como `reason`. Lista vazia é a resposta de quem manteve o nível.

**Reclassificação sem motivo é achado** (`audit-record-schema`), e a última reclassificação
termina em `level_final`. `null` vale para nível sem fonte, como em `metrics`. Registro
`1.0`, sem os três campos, continua válido. **Limite declarado:** a fonte é a seção, que tem
uma reclassificação só; uma mudança de nível fora dela, depois do Gate 1, só entra se quem
reclassificou a registrou em `decisions[]`.

### 5. `sources` declara de onde veio cada número

`metrics.sources` é um objeto `{<campo ou família>: <quem reportou>}` — por exemplo
`{"prs": "collect.sh", "tokens": "claude-code"}`. A regra é `metrics-source-required`.

**Número sem fonte é achado**, não métrica. É a mesma construção de `usage_log` no estado
da entrega: o que distingue um número reportado de um número inventado é o campo que diz
quem o reportou.

## Quem escreve, e quando

| Momento | Quem | O que grava |
|---|---|---|
| closeout, **antes** de remover qualquer artefato transitório | `.ai/skills/artifact-retention.md` | o arquivo inteiro, com `closed_at` |
| closeout, no preenchimento de `metrics` | `.ai/skills/delivery-metrics.md` | o bloco `metrics` e o `sources` |
| depois de `closed_at` | **ninguém** | correção é evento novo, nunca reescrita |

A ordem é regra, e tem executor: `retention-order` acusa
`artifact_retention.transient_artifacts_removed: true` com `audit_record_path` vazio ou
apontando arquivo que não existe em disco. **Nada é removido antes de o registro existir.**

## O que este registro NÃO é

- **Não é o closeout.** O closeout é documento de entrega, escrito para quem lê; este é
  dado estruturado, escrito para quem verifica. `closeout_summary_path` liga os dois.
- **Não é gate.** Nenhuma decisão de merge, fechamento ou release é tomada a partir de
  `metrics`. Ver `.ai/commands/metrics-report.md`, seção de proibições.
- **Não é série temporal nem dashboard.** Esta versão do framework não exporta métrica
  para fora do repositório.
