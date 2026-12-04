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
planejamento deixou de ser fingido. A travessia agora passa por artefatos reais — spec,
contract check e task card — e por **dois** guards que eram `[pendente: F4]` e são
`[ativo]`.

O que **continua** pendente é a **saída** da sala de espera
(`WAITING_HUMAN_CHECKPOINT -> TASKING`, F5): a aprovação humana com âncora externa. A
distinção entrada/saída é o que torna o fechamento parcial honesto — entrar na sala de
espera é verificável hoje; sair dela não é.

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
| `stub-checkpoint.md` | stand-in do estágio de aprovação, **sem trava**. A F5 fecha |
| `stub-pr-description.md` | stand-in do estágio de PR, **sem trava**. A F6 fecha |
| `stub-closeout.md` | stand-in do estágio de fechamento, **sem trava**. A F8 fecha |
| `GAPS.md` | **GERADO** por `checks/walking-skeleton.sh`. É a saída principal do executor |

**Artefato real não é stand-in.** Os cinco primeiros nascem de template do payload e são
materializados pelo executor na árvore canônica temporária, porque guards **ativos** os
exigem em disco. Os três `stub-` são a versão mais degenerada possível de estágios que
ainda não existem. O passo 7 do executor confronta a distinção: tudo o que não está na
lista de artefatos reais **tem** de carregar o prefixo literal `stub-`.

O estado **ganhou `planning{}`** na `v0.5.0`, porque o campo passou a existir no esqueleto
do template e passou a ter regra que o lê (`planning-contract-gate`). Ele **não** ganha
`prs{}`, `human_checkpoints{}` nem `follow_ups{}`: esses continuam sem existir no schema, e
acrescentá-los aqui violaria a regra de que campo sem regra que o leia é proibido — viraria
mutante vivo por construção no dia em que a regra chegar.

`planning.gate1_approved` fica em **`false`**, e é isso que mantém a honestidade da
travessia: a entrega passou pela sala de espera do checkpoint sem a aprovação, e o achado de
`planning-contract-gate` que isso produziria é silenciado **só** porque a entrega está
`closed` — classe de isenção `progressao`. Trocar o campo para `true` aqui seria fabricar a
aprovação que a F5 existe para registrar.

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
