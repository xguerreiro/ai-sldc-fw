# DEC-004 — crescimento aditivo do schema do estado para o planejamento Level 3

- **Status:** aceita
- **Data:** 2026-12-03
- **Versão que a implementa:** `v0.5.0`
- **Nível de mudança:** `fundacional-aditivo` (ver `EVOLUTION.md`)

## Contexto

A `v0.5.0` fecha o Level 3: a mudança que atravessa duas camadas passa a ter requisito com
id, contrato explicitado e tasks pequenas, com o avanço travado por guard verificável.

Isso exige **crescer o schema do estado da entrega**, que é fundação congelada
(`EVOLUTION.md`, seção "Fundação congelada"). Três acréscimos:

1. o bloco `planning{}`, com quatro booleanos em `false`;
2. quatro chaves novas em `artifacts{}` — `clarification`, `contract_check`, `spec`,
   `task_slicing`;
3. `requirements: []` em cada item de `tasks{}`.

E duas promoções de guard em `framework/agent/state-machine.md`:
`PLANNING -> WAITING_HUMAN_CHECKPOINT` e `PLANNING -> TASKING` saem de `[pendente: F4]`
para `[ativo]`.

## Decisão

**O crescimento é `fundacional-aditivo`, não `fundacional`: decision-log sim, bump MENOR.**

Os três acréscimos **não alteram nem removem contrato existente**. Todo campo novo tem
default seguro (`false` para booleano, `[]` para lista), e nenhum estado escrito contra a
`schema_version` `1.0` da `v0.4.0` deixa de ser válido por causa deles: as regras que leem
os campos novos tratam **ausência como `false`** e **lista ausente como achado só em Level 3
e acima com DoR `done`**.

A `schema_version` **permanece `"1.0"`**. Ela acompanha MAIOR.MENOR do contrato do schema, e
adição compatível não a move — mover a versão vigente num acréscimo compatível obrigaria
toda entrega aberta a ser reescrita para satisfazer uma regra que não mudou para ela.

## Alternativas rejeitadas

**Bump MAIOR (`v1.0.0`).** Rejeitada porque tornaria o custo de **endurecer** a fundação
indistinguível do custo de **quebrá-la** — e o resultado previsível disso é que ninguém
endurece nada. É exatamente a razão pela qual o nível `fundacional-aditivo` existe desde a
`v0.1.0`, em vez de ter sido inventado como remendo aqui.

**Acrescentar os campos de uma vez, incluindo `human_checkpoints{}` e `prs{}`.** Rejeitada
pela regra de que **campo no schema sem regra que o leia é campo que o agente preenche sem
consequência** — e que vira mutante vivo por construção no dia em que a regra chegar. Cada
campo nasce na entrega que cria a regra que o lê.

**Não acrescentar `gate1_approved` até existir quem o escreva.** Rejeitada, e esta é a
escolha menos óbvia das três. O campo entra agora **porque o guard o lê**, e nada nesta
versão o escreve. A consequência é deliberada: entrega Level 3 **com mudança de contrato não
sai de `PLANNING`**. O framework não deixa passar o que ainda não sabe aprovar, e a
alternativa — deixar o campo fora e o guard sem a condição — produziria uma passagem livre
com aparência de gate.

## Consequências

- **Uma entrega Level 3 com contrato fica bloqueada na sala de espera do checkpoint**, e
  isso não é defeito a ser consertado escrevendo `true` no campo. Quem fizer isso está
  aprovando o próprio gate.
- **Três regras de classe `progressao` passam a existir** — `planning-contract-gate`,
  `task-requirements-link` e `task-card-exists` —, e com elas o ramo de silenciamento por
  `final_status` deixa de ser exercitado só numa direção. A suíte prova as duas: progressão
  silencia em entrega congelada, integridade sobrevive.
- **A divisão TIPO × GATE nos booleanos de `planning{}` é obrigatória.** O tipo é
  `integridade` (`state-form-comprehensible`, nunca silencia); o gate é `progressao`
  (`planning-contract-gate`, silencia em entrega parada). Sem a divisão, um
  `gate1_approved: "true"` numa entrega `frozen` não seria acusado por ninguém.
- **Coerção não abre gate.** Ausência conta como `false`; `0`, `1`, `"true"`, `"false"` e
  `"no"` não satisfazem. Só o booleano `true` satisfaz, e isso tem caso falsificante por
  forma de coerção na suíte.
