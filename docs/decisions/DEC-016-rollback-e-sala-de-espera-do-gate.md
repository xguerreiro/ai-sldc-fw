# DEC-016 — o plano de rollback não exige o exercício, e a sala de espera do gate é conferida

- **Status:** `aceita`
- **Data:** 2027-01-02
- **Versão que a implementaria:** `v3.3.0`
- **Nível de mudança:** `normal`. D-2 é `compatível`; D-3 faz entrega em andamento passar a
  reprovar, e por isso o bump é MENOR e a release lista o caso em *O que passa a reprovar*

## Contexto

Duas entregas de teste construídas sobre a `v3.2.0`, no app sintético de
`checks/scenario-target.sh` (branch `claude/entregas-teste-9d9cc9`, `sandbox/entregas-teste/LEIA-ME.md`), acharam
dois defeitos que bloqueiam um piloto numa squad:

- **D-2 — a L4 operacional não tinha caminho legítimo para `TASKING`.** A skill
  `rollback-plan` manda deixar `Validação do rollback` em branco até o rollback ser
  exercitado, e o exercício só existe depois do código. `safety-flag-has-section` exigia
  essa seção preenchida com `rollback_plan_done: true` em pós-PLANNING, e `TASKING` já conta.
  A entrega tinha duas saídas: fabricar a validação, ou deixar `rollback_plan_done` em
  `false` e reprovar em `l4-rollback-when-operational`.
- **D-3 — o humano aprovava o gate sobre artefato que o lint não conferia.**
  `planning-flag-has-section`, `safety-flag-has-section` e a segunda perna de
  `spec-lens-before-gate1` usavam `STATUS_POS_PLANNING`, que exclui
  `WAITING_HUMAN_CHECKPOINT` de propósito. Na sala de espera, um booleano em `true` sem a
  seção em disco e a lente ainda pendente não eram achado, e o nome
  `spec-lens-before-gate1` promete "antes do Gate 1".

**Reprodução, executada.** Os quatro casos novos do `selftest-artifacts.py`, rodados contra
o motor e o catálogo da `v3.2.0` (`git show HEAD:…`, numa cópia), dão `FALHAS=4`:

- `spec-lens-before-gate1/sala-de-espera-exige-a-lente` e
  `planning-flag-has-section/sala-de-espera-com-booleano-sem-secao` passam sem achado: esse
  é o D-3;
- `safety-flag-has-section/sala-de-espera-com-booleano-sem-secao` também passa sem achado,
  ainda o D-3;
- `safety-flag-has-section/plano-de-rollback-sem-validacao-e-conforme` reprova: esse é o D-2.

Com o motor novo, os quatro passam.

## Decisão

1. **D-2.** `rollback_plan_done` declara o **plano** feito, e a regra passa a exigir as três
   seções dele: `O que pode dar errado`, `Desligar sem reverter` e `Reverter`.
   `Validação do rollback` sai de `SAFETY_SECOES_ROLLBACK` e se ancora no booleano próprio,
   `rollback_validated`, cobrado por `rollback-validated-evidence`, que não muda. A marca do
   cabeçalho em `templates/safety.md` passa a dizer "em branco até o rollback ser
   exercitado; obrigatória com `rollback_validated: true`".
2. **D-3.** As três regras que ancoram uma **afirmação** em disco passam a rodar também em
   `WAITING_HUMAN_CHECKPOINT`, por um gatilho novo, `_em_gate_ou_pos_planning`. A sala de
   espera continua isenta das regras que cobram **progressão** (o booleano em `false`, o
   artefato ainda por fazer), e `STATUS_POS_PLANNING` não muda.
3. **Texto.** A tabela `Planejar Level 3` da `context-loading-policy` ganha a etapa da lente
   (com porta de mão única, antes de abrir o Gate 1). A `level-policy` já a exigia, e a
   tabela não a listava. A `level-policy` e o `rules.yaml` trocam "quatro" por "três".

## Opções consideradas

- **D-2, manter a seção e aceitar texto de intenção nela.** Descartada: é a fabricação que a
  skill proíbe, com a aparência do campo cheio.
- **D-2, cobrar a validação só a partir de `VERIFYING_TASK`.** Descartada: o exercício do
  rollback depende de ambiente e de deploy, não do status da entrega, e já tem gatilho
  próprio em `rollback_validated`.
- **D-3, incluir a sala de espera em `STATUS_POS_PLANNING`.** Descartada: ligaria também as
  regras de progressão, que acusariam o lugar certo de esperar.

## Consequências

- **O que passa a reprovar.** Uma entrega em `WAITING_HUMAN_CHECKPOINT` com booleano de
  planejamento ou de `safety.md` em `true` e a seção ausente ou vazia; e uma L3+ com porta
  de mão única aberta esperando o gate com `spec_review_done` diferente de `true`. Para
  corrigir, escreva a seção ou volte o booleano a `false`, e rode a lente antes de abrir o
  gate.
- **O que deixa de reprovar.** Plano de rollback com `Validação do rollback` em branco e
  `rollback_validated` diferente de `true`.
- As três entregas de teste (L2, L3 e L4) continuam com 0 erro no motor novo
  (`check-artifacts.py --severity erro`, executado).

## Como a decisão é verificada

`python3 framework/lint/selftest-artifacts.py`: quatro casos substituídos e três novos, com
os pares falsificante e legítimo da sala de espera e o plano sem validação. `FALHAS=0` no motor
novo e `FALHAS=4` no da `v3.2.0`. O resto fica com `checks/sanity-central.sh`.

## Limites declarados

- A sala de espera não diz **qual** gate está aberto. Uma entrega esperando o Gate 2 já
  passou pelo Gate 1, e a lente já é exigida ali pela perna da ordem. A extensão não muda
  isso.
- D-1 e D-4 a D-9, do mesmo `LEIA-ME`, ficam fora desta decisão.

## Aprovação

- Quem: xguerreiro
- Quando: 2027-01-02
- Citação literal: `Sim, comece`
