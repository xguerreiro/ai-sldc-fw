# DEC-010 — a unidade de artefato é a SEÇÃO, e o estado não muda

## Status

aceita

## Contexto

Uma entrega Level 5 completa produzia **21 arquivos**: 19 no diretório da entrega e 2 no
arquivo morto. O exemplar `framework/examples/exemplar-l4-completo/` é a medição, não a
estimativa — os 19 estão listados no histórico do `git`.

O custo não era o número em si. Era o que o número fazia com três coisas:

1. **A leitura.** Quem revisa uma entrega abre 19 arquivos e reconstrói a ordem deles de
   cabeça. O `delivery-map.md` tinha `Riscos da entrega` e o `design-doc.md` tinha
   `Riscos de projeto`, com o mesmo `RISK-NNN` escrito duas vezes e mitigações que podiam
   divergir sem nada acusar.
2. **A seleção.** `.ai/skills/artifact-selection.md` existe para que o agente decida
   **quais** artefatos a entrega merece, e a regra absoluta dela é que artefato que não
   reduz risco nem responde decisão é proibido. Com 19 arquivos possíveis, a decisão
   "criar ou não criar" era tomada 19 vezes por entrega, e o caminho mais curto — criar
   todos — era também o mais defensável na frente de um humano.
3. **O custo aparente de uma entrega pequena.** Um Level 3 legítimo criava `spec.md`,
   `contract-check.md` e, se houvesse gate, um `human-checkpoint-CHK-001.md`. Três
   arquivos para uma mudança de duas camadas é o tipo de número que um time olha uma vez e
   decide contornar o framework.

O que **não** era o problema: o conteúdo. Cada seção dos 19 arquivos responde a uma
pergunta que alguma regra lê ou que algum humano decide. Uma consolidação que removesse
conteúdo seria redução de governança disfarçada de redução de fragmentação, e é
exatamente o que esta decisão **não** faz.

## Decisão

**A unidade de artefato passa a ser a SEÇÃO, e não o arquivo.** Uma entrega Level 5 com uma
task e um PR produz **9** arquivos no diretório da entrega e 2 no arquivo morto:

```text
.ai/deliveries/<delivery-id>/
├── delivery-state.json
├── intake.md
├── planning.md
├── safety.md
├── approvals.md
├── task-card-<TASK-NNN>.md
├── implementation-report-<TASK-NNN>.md
├── review-record-<PR-NNN>.md
└── closeout.md

.ai/deliveries/_archive/
├── <delivery-id>-audit.json
└── <delivery-id>-closeout.md
```

As consolidações, e o que substituiu o quê:

| Arquivo consolidado | Absorveu |
|---|---|
| `intake.md` | `context-discovery.md`, `classification.md` |
| `planning.md` | `spec.md`, `contract-check.md`, `design-doc.md`, `delivery-map.md`, `pr-strategy.md` |
| `safety.md` | `risk-review.md`, `rollback-plan.md` |
| `approvals.md` | `human-checkpoint-<CHK-NNN>.md`, um por checkpoint |
| `review-record-<PR-NNN>.md` | `pr-description-<PR-NNN>.md`, `ai-review-<PR-NNN>.md`, `pr-review-<PR-NNN>.md` |
| `closeout.md` | `learning-update.md` |

**Permanecem separados, e o motivo de cada um é diferente:**

- `delivery-state.json` — é o único artefato **estruturado**, lido por `json.load` por 27
  regras. Juntá-lo a um arquivo de prosa trocaria o formato que é fail-closed por um que
  não é;
- `<delivery-id>-audit.json` — é **imutável depois do `closed_at`**, verificado pela camada
  3 de `.ai/metrics/verify.sh` contra o `git`. Artefato imutável no mesmo arquivo que um
  mutável torna a imutabilidade inverificável;
- `task-card-<TASK-NNN>.md` e `implementation-report-<TASK-NNN>.md` — têm **cardinalidade
  por task**, e o motivo é operacional, não estético: sub-branch de task não escreve o
  estado, e duas tasks em paralelo em arquivos separados é a única forma de não produzir
  conflito de merge no artefato de governança;
- `review-record-<PR-NNN>.md` — mesma razão, por PR.

**Quatro coisas NÃO mudam, e elas são a decisão tanto quanto a consolidação:**

1. **`delivery-state.json` não muda em nada.** `schema_version` continua `1.0`. As 13
   chaves de `artifacts{}` e os 11 booleanos de `planning{}` são **semânticos**, nunca
   foram nomes de arquivo, e passaram a marcar **seção** em vez de arquivo. Nenhum campo
   foi removido, renomeado ou fundido.
2. **Cada gate continua sendo lido por gate.** As decisões vivem em `human_checkpoints{}`,
   item por item, com o campo `gate` de cada um, e os guards de
   `.ai/agent/state-machine.md` leem por gate. Consolidar os **registros** num arquivo não
   consolida as **decisões**: nenhuma aprovação passa a valer por outra.
3. **Nenhuma regra foi removida.** As 81 do catálogo continuam lá; o que mudou foi **em
   qual arquivo** 15 delas encontram a seção que leem. Uma regra nova entrou —
   `artifacts-legacy-layout`, a 82ª —, e ela só avisa.
4. **O veredito da revisão de risco continua bloqueante** e o rollback continua
   obrigatório sempre em Level 5 — e esta entrega foi a que tornou o "sempre"
   **verificável**: `l4-rollback-when-operational` cobrava só a perna de
   `planning.is_operational`, e bastava declarar `false` numa entrega Level 5 para o gate
   deixar de morder. Ver as consequências, abaixo.

**Os dois formatos valem, e o antigo é nomeado.** O verificador lê o nome consolidado **e**
o legado, com as mesmas regras sobre as mesmas seções, e um artefato em nome antigo recebe
o aviso `artifacts-legacy-layout` nomeando o destino e o comando de migração. O migrador é
payload: `.ai/lint/migrate-artifacts.py`.

## Opções consideradas

| Opção | Rejeitada porque |
|---|---|
| **remover artefatos em vez de consolidá-los** | é redução de governança com o nome de redução de fragmentação. Cada seção dos 19 arquivos responde a uma pergunta que uma regra lê ou um humano decide, e o pedido era reduzir fragmentação |
| **um arquivo único por entrega** | juntaria o `delivery-state.json` (estruturado, lido por `json.load`) com prosa, e juntaria o task card de duas tasks paralelas no mesmo arquivo — o lugar onde conflito de merge é mais caro e menos informativo |
| **`###` como fronteira de seção, com `##` agrupando os blocos** | `secoes()` do motor quebra em `## ` e `spec.md` põe `### REQ-001` **dentro** de `## Critérios de aceite`, cujo corpo `spec-acceptance-testable` lê. Promover `###` a fronteira quebraria essa regra, e o conserto exigiria mexer no leitor que 80 regras usam |
| **manter o teto de 40 linhas como teto de ARQUIVO** | `planning.md` traz spec, contrato, design, mapa e estratégia de PRs: o teto passaria a morder **toda** entrega Level 4 legítima. Aviso com maioria de falso-positivo não é gate, é ruído que ensina a desligar o lint. O teto passou a ser do **bloco de spec** |
| **reprovar o formato antigo com mensagem de migração** | contradiz a regra de isenção do `registry.md`: entrega concluída não é reaberta para satisfazer uma regra que não existia quando ela foi fechada. Reprovaria toda entrega fechada antes da `v2.0.0` |
| **aceitar os dois formatos em silêncio, para sempre** | o repositório ficaria com dois contratos permanentes e nenhuma migração, e é a trava que existe em dois lugares e concorda em nenhum |
| **remover `_archive/<delivery-id>-closeout.md` para fechar em 10 arquivos** | é a saída da retenção, o que sobrevive quando o transitório é apagado. Removê-lo cortaria auditoria, não fragmentação — e o alvo era 9 arquivos no diretório **ativo**, que foi atingido |

## Consequências

Positivas:

- uma entrega Level 5 completa cai de **21 para 11** arquivos, e o diretório ativo de **19
  para 9**. Uma Level 3 com contrato cai de 3 artefatos de planejamento para **1**;
- o `RISK-NNN` duplicado entre design e mapa deixou de existir: uma tabela só,
  `Riscos da entrega`, com coluna de fase;
- a **lista (b)** de `artifact-selection` ganhou lugar em disco — a seção
  `Artefatos não gerados` de `intake.md`. Antes ela sobrevivia à sessão só como
  `not_required` no estado, e a razão de cada omissão não sobrevivia a lugar nenhum;
- o **teto de spec** passou a medir o que sempre quis medir: o tamanho da spec, não o
  tamanho do arquivo que a contém;
- três defeitos **pré-existentes** foram fechados por esta entrega ter tocado o território
  deles, e os três estão no `CHANGELOG.md` da `v2.0.0`: a segunda perna de
  `l4-rollback-when-operational` (Level 5 exige rollback **sempre**, e agora o executor
  concorda com a política), as asserções de seção do cenário `S-03` — que comparavam
  títulos sem o prefixo `## ` e portanto **passavam sem casar nada** — e o check 10 de
  `validate-source.sh`, que reprovava desde a `v1.1.0`.

Negativas, e declaradas:

- **`planning.md` tem 26 seções no template.** Um Level 5 completo usa todas; um Level 3
  usa de 6 a 12 e **deleta** o resto. A tentação que isso cria é nova — preencher a seção
  porque ela está no template — e ela é a mesma cerimônia de antes com um custo aparente
  menor. É por isso que a regra de altitude ficou **mais** explícita em
  `.ai/agent/level-policy.md` e em `.ai/skills/artifact-selection.md`, em vez de menos;
- **duas regras passaram a ser gateadas pela presença do bloco.**
  `risk-review-verdict` e `contract-consumers-evidence`/`contract-breaking-versioning` não
  podem exigir a sua seção de todo `safety.md` ou `planning.md`, porque os blocos de risco e
  de contrato são `(OPCIONAL)`. O gate é fail-closed na direção que importa — basta **uma**
  seção do bloco para o bloco contar como presente — e o que obriga o bloco a existir
  continua no **estado** (`l5-risk-review`, `planning-contract-gate`,
  `breaking-consumers-evidence`). O par de controle de cada gate está na suíte;
- **uma colisão de título teve de ser resolvida por renomeação.** `ai-review` e `pr-review`
  tinham os dois um `## Orçamento de diff`, e `secao_por_titulo` devolve a **primeira** que
  casa: no arquivo consolidado a regra da triagem leria a seção da revisão humana, em
  silêncio. O lado da revisão humana passou a ser `## Aderência ao orçamento de diff`, e o
  migrador faz essa reescrita — é a **única** reescrita de título que ele faz;
- **o teto de 60 linhas do bloco de design continua sem executor.** Era assim antes da
  consolidação e continua sendo; o limite está declarado no template, em
  `level-policy.md` e no catálogo, em vez de fingido como cobertura;
- **o nível de mudança é `fundacional`**, porque guards de `.ai/agent/state-machine.md`
  mudaram de pré-condição: eles nomeiam outro arquivo. Bump **MAIOR**, `v2.0.0`.

## Como a decisão é verificada

| O que | Executor |
|---|---|
| o formato novo passa limpo em `--severity erro` | `framework/lint/check-examples.sh`, passo 1, sobre os dois exemplares |
| cada regra tem caso falsificante **e** legítimo no formato novo | `framework/lint/selftest-artifacts.py`, 612 casos |
| o formato **antigo** continua sendo verificado pelas mesmas regras | os casos `legado/*` da suíte, um por artefato consolidado |
| o aviso de formato antigo nomeia o destino e **não bloqueia** | os casos `artifacts-legacy-layout/*`, um por linha da tabela `LEGADO_PARA_CONSOLIDADO` |
| o veredito `não pode seguir` bloqueia, e o bloco de risco ausente não é falso-positivo | o par `risk-review-verdict/bloco-de-risco-presente-sem-veredito` e `risk-review-verdict/safety-so-com-o-bloco-de-rollback` |
| cada gate continua validado separadamente | a família de `human_checkpoints{}` da suíte, inalterada: ela lê o **estado**, que não mudou |
| rollback ausente bloqueia Level 5, mesmo com `is_operational: false` | `l4-rollback-when-operational`, segunda perna, com três casos na suíte |
| a migração não perde seção, e o destino já existente é fail-closed | `checks/migration.sh`, 5 passos sobre cópia descartável |
| todo template tem exemplar e é citado por >=1 skill | check 9 de `framework/lint/validate-source.sh` |
| nenhum alvo do catálogo ficou sem template, nos dois sentidos | `framework/lint/check-examples.sh`, passo 3 |
