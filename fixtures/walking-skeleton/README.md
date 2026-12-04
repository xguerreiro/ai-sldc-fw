# Esqueleto ambulante — conteúdo DESCARTÁVEL, não-payload, com data de morte

**Este diretório é descartável.** Nada aqui é payload, nada aqui é template, nada aqui é
exemplar conforme, e nada aqui é instalado em repositório filho. É teste de composição e
fonte de evidência, e tem data de morte declarada abaixo.

- **Criado em:** 2026-12-03, na entrega `v0.4.0`.
- **Data de morte:** **a F8 DELETA este diretório.** O gate de saída da F8 exige que
  `fixtures/walking-skeleton/` **não exista mais**, substituído pelo exemplar real em
  `framework/examples/`, que é verificado pelo próprio lint.

Esqueleto que sobrevive ao exemplar real vira **segunda fonte de verdade** sobre a mesma
coisa — e duas fontes sobre o mesmo contrato driftam, que é o defeito que este framework
inteiro existe para não ter.

## Por que existe

A decomposição do roteiro é **horizontal no eixo do ciclo de entrega**: a F4 entrega o
estágio de planejamento, a F5 o de aprovação, a F6 o de revisão, a F8 o de fechamento.
Consequência direta: **nenhuma entrega alcançaria `DONE` antes da `v0.9.0`**, e disso
nascem dois problemas que não se resolvem sozinhos.

1. **A composição da máquina de estados só seria exercitada no fim.** Guards escritos em
   quatro fases diferentes se encontrariam pela primeira vez na F8. Guard que contradiz
   outro aparece no dia em que os dois se encontram.
2. **Laço de dependência na rampa de severidade.** As regras de classe `portada` nascem em
   `aviso`, e a promoção a `erro` depende do gatilho de evidência de
   `DEC-002` — uma lista de não-conformidades colhida em **entregas reais**. Mas entrega
   real completa só existiria na `v0.9.0`. Sem quebrar o laço, as regras de F4, F5 e F6
   ficariam cinco fases em `aviso`, esperando um insumo que ninguém poderia produzir.

O esqueleto quebra os dois: **uma** entrega Level 3 atravessa `NEW → DONE` usando a versão
mais degenerada possível de cada estágio que ainda não existe.

## O que a F4 fechou aqui

A lacuna `PLANNING -> WAITING_HUMAN_CHECKPOINT` **desapareceu** do `GAPS.md`: o estágio de
planejamento deixou de ser fingido. A travessia passa por artefatos reais — spec, contract
check e task card — e por **dois** guards que eram `[pendente: F4]` e são `[ativo]`.

## O que a F5 fechou aqui

A lacuna `WAITING_HUMAN_CHECKPOINT -> TASKING` **desapareceu** do `GAPS.md`: o estágio de
aprovação deixou de ser fingido. Três mudanças, e as três são verificáveis:

1. **`stub-checkpoint.md` foi DELETADO**, não melhorado. No lugar dele há
   `human-checkpoint-CHK-001.md`, artefato **real** do template `human-checkpoint.md`, com
   a seção "Limites desta evidência" presente e não editada.
2. **O estado ganhou `human_checkpoints{}`**, porque o campo passou a existir no esqueleto
   do template e passou a ter **sete** regras que o leem.
3. **`planning.gate1_approved` virou `true`** — e isso deixou de ser fabricação, porque
   agora existe o checkpoint que o escreve. A regra `gate1-written-by-checkpoint` reprova
   o campo em `true` sem o checkpoint de Gate 1 aprovado e com citação.

**A tranca mora na SAÍDA da sala de espera, não na entrada**, e é por isso que o
fechamento parcial da F4 era honesto: entrar era verificável; sair não era.

**E uma contradição herdada da F4 foi fechada no caminho.** O
`task-card-TASK-001.md` tinha o item `- [ ] checkpoints obrigatórios aprovados`
**desmarcado** enquanto o estado declarava `definition_of_ready: "done"` para a mesma task —
contradição que nada acusava, porque o cruzamento do card com o campo do estado é da F6
(`dor-checklist-coherent`). O item está **marcado** agora, e marcá-lo deixou de ser
fabricação: existe o `CHK-001` aprovado que o justifica. A F6 encontra o esqueleto coerente
em vez de ter de escolher entre duas saídas ruins.

## O que a F6 fechou aqui

As **quatro** lacunas do estágio de PR **desapareceram** do `GAPS.md`:
`VERIFYING_TASK -> PREPARING_PR`, `PREPARING_PR -> REVIEWING_PR`,
`REVIEWING_PR -> WAITING_HUMAN_REVIEW` e `WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED`. O
estágio de PR deixou de ser fingido. Quatro mudanças, e as quatro são verificáveis:

1. **`stub-pr-description.md` foi DELETADO**, não melhorado — o mesmo movimento do
   `stub-checkpoint.md` na F5. No lugar dele há **três** artefatos reais dos templates da
   `v0.7.0`: `pr-description-PR-001.md`, `pr-review-PR-001.md` e `ai-review-PR-001.md`.
2. **O estado ganhou `prs{}`, `verification_baseline{}` e `regressions_detected[]`**,
   porque os três campos passaram a existir no esqueleto do template e passaram a ter
   regra que os lê.
3. **O Gate 3 ganhou mecanismo**, e ele reusa o registro de checkpoint: `CHK-002` é um
   checkpoint de `gate: "3"` aprovado com citação literal e âncora. É o guard de
   `WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED` que o cobra.
4. **O `task-card-TASK-001.md` continua com o checklist inteiro marcado** — e agora isso é
   **verificado**: a regra `dor-checklist-coherent` nasceu nesta versão e cruza o campo
   `definition_of_ready` do estado com o checklist do card. A contradição que a F4 anunciou
   e a F5 fechou no caminho passou a ter executor.

**`ai_review_mode` fica NULO de propósito, e isso é o oposto de uma lacuna.** Esta entrega
é **Level 3**, onde o modo é `(OPCIONAL — obrigatória se Level 4 ou 5)` — e a seção "Modo de
revisão" do `ai-review-PR-001.md` está **DELETADA**, como manda o template. Preenchê-la
aqui exigiria declarar `independent` e **inventar** a âncora que o nível não pede, que é
exatamente a fabricação que a `v0.7.0` existe para tornar caro. O ramo `independent` é
coberto pela suíte adversarial e por `fixtures/rules/pr/`, onde a âncora pode ser sintética
sem se apresentar como travessia real.

**Toda a FEATURE-003 é sintética, e as âncoras externas de `CHK-001` e `CHK-002` também.** A entrega
nunca existiu e o repositório das URLs não existe — está declarado no próprio
`assumptions` do estado. O que o executor exerce aqui é o **formato** da âncora, que é o
que a regra `checkpoint-decision-ref` afere; conferir a referência do outro lado exigiria
rede dentro de um gate, e o limite está declarado em `framework/lint/rules.yaml`
(`limite_declarado_ancora_opaca`).

## A trava de contenção

- Todo stand-in tem o prefixo literal **`stub-`** no nome do arquivo, para ser impossível
  confundir com template.
- **Nenhum arquivo de `framework/` referencia este diretório** — nem skill, nem template,
  nem `context-loading-policy.md`, nem documentação. Verificado por
  `checks/walking-skeleton.sh`, passo 6.
- Os stand-ins **não são templates**: não os mova para `framework/templates/`, não remova o
  prefixo `stub-`, não os cite de nenhuma skill e **não os melhore** para "já ficarem bons".
  Stand-in bom é a tentação exata que transforma fixture em payload sem trava, e artefato
  sem trava que se torna o modelo que os filhos imitam ensina o erro por few-shot.

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `delivery-state.json` | a entrega Level 3 atravessando a cadeia inteira, `NEW → DONE` |
| `implementation-report-TASK-001.md` | artefato **real** (template da F2). Existe porque o guard ativo `IMPLEMENTING_TASK -> VERIFYING_TASK` exige relatório existente e preenchido |
| `spec.md` | artefato **real** (template da F4). Existe porque o guard ativo `PLANNING -> WAITING_HUMAN_CHECKPOINT` exige a spec em disco, não só `artifacts.spec = done` |
| `contract-check.md` | artefato **real** (template da F4). A travessia declara mudança de contrato, e o guard exige `planning.contract_check_done` sobre um artefato que existe |
| `task-card-TASK-001.md` | artefato **real** (template da F2). Existe porque o guard ativo `TASKING -> READY_FOR_IMPLEMENTATION` passou a exigir o card da task em disco |
| `human-checkpoint-CHK-001.md` | artefato **real** (template da F5). O Gate 1, com citação literal e âncora |
| `human-checkpoint-CHK-002.md` | artefato **real** (template da F5). O **Gate 3**, que ganhou mecanismo na F6 |
| `pr-description-PR-001.md` | artefato **real** (template da F6). O guard `PREPARING_PR -> REVIEWING_PR` o exige em disco |
| `pr-review-PR-001.md` | artefato **real** (template da F6). O diff conferido contra a task |
| `ai-review-PR-001.md` | artefato **real** (template da F6), com a seção de modo **deletada** porque a entrega é Level 3 |
| `stub-closeout.md` | stand-in do estágio de fechamento, **sem trava**. A F8 fecha |
| `GAPS.md` | **GERADO** por `checks/walking-skeleton.sh`. É a saída principal do executor |

**Artefato real não é stand-in.** Os **nove** artefatos reais nascem de template do payload
e são materializados pelo executor na árvore canônica temporária, porque guards **ativos**
os exigem em disco. O `stub-closeout.md` é o **último** stand-in, e é a versão mais
degenerada possível de um estágio que ainda não existe. O passo 7 do executor confronta a
distinção: tudo o que não está na lista de artefatos reais **tem** de carregar o prefixo
literal `stub-`.

O estado **ganhou `planning{}`** na `v0.5.0`, **`human_checkpoints{}`** na `v0.6.0` e
**`prs{}`, `verification_baseline{}` e `regressions_detected[]`** na `v0.7.0` — em todos os
casos porque o campo passou a existir no esqueleto do template e passou a ter regra que o
lê. Ele **não** ganha `follow_ups{}`: esse continua sem existir no schema, e acrescentá-lo
aqui violaria a regra de que campo sem regra que o leia é proibido — viraria mutante vivo
por construção no dia em que a regra chegar.

`planning.gate1_approved` saiu de `false` para **`true`** na `v0.6.0`, e a travessia ficou
MAIS honesta, não menos. Antes, a entrega tinha passado pela sala de espera **sem** a
aprovação, e o achado de `planning-contract-gate` que isso produzia era silenciado **só**
porque a entrega está `closed` — classe de isenção `progressao`. Agora o campo está em
`true` porque existe o `CHK-001` que o escreveu, com citação literal e âncora: a travessia
deixou de depender da isenção para parecer limpa.

## Estados visitados pela cadeia

`NEW` · `DISCOVERY` · `CLASSIFIED` · `PLANNING` · `WAITING_HUMAN_CHECKPOINT` · `TASKING` ·
`READY_FOR_IMPLEMENTATION` · `IMPLEMENTING_TASK` · `VERIFYING_TASK` · `PREPARING_PR` ·
`REVIEWING_PR` · `WAITING_HUMAN_REVIEW` · `MERGED_OR_ACCEPTED` · `CLOSEOUT` · `DONE`

## Ramos alternativos não exercitados

Linhas lidas por `checks/walking-skeleton.sh`, passo 2. Estado nem visitado nem justificado
aqui é **FAIL**.

- ramo alternativo não exercitado: BLOCKED — bloqueio que o framework não modela (decisão de produto, dependência externa, indisponibilidade de quem aprova). A entrada é por decisão humana registrada e a saída é manual, de qualquer ponto da cadeia: não há caminho feliz que o atravesse.
- ramo alternativo não exercitado: BLOCKED_BY_REGRESSION — exige regressão detectada na verificação, isto é, falha ausente do baseline capturado antes. A cadeia do esqueleto é um caminho feliz; forjar a regressão aqui exigiria forjar o baseline, e baseline forjado é exatamente o que o framework existe para não aceitar.
- ramo alternativo não exercitado: BLOCKED_BY_REQUIRED_FOLLOW_UP — depende do campo `follow_ups{}`, que não existe neste schema e nasce na F8. Visitar o estado sem o campo que define a condição de entrada seria visitar um rótulo, não um estado.

## O que isto libera a partir da `v0.4.0`

Dogfood real cinco fases antes: é possível conduzir uma entrega Level 3 de verdade no
repositório filho, fingindo à mão os estágios que faltam, **desde que** as
não-conformidades encontradas sejam registradas no `GAPS.md`. É esse acúmulo que alimenta o
gatilho de evidência da `DEC-002` — e sem ele a rampa de severidade nunca sai do lugar.
