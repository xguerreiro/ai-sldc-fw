# DEC-015 — as travas de nível se ancoram no disco, e as saídas por baixo fecham

- **Status:** `aceita`. Q1 e Q2 respondidas (ver `## Questões respondidas`)
- **Data:** 2026-12-31
- **Versão que a implementaria:** a decidir na release; as fatias A a C mudam o motor de lint
  e o catálogo, a D estende a S3 da `DEC-014`
- **Nível de mudança:** varia por parte (ver `## Nível de mudança, por parte`)

## Contexto

Uma análise de sanidade dos níveis, feita sobre o `main` em `9e50c07`, confrontou a
definição de cada nível em `agent/level-policy.md` com o núcleo dos dois stubs, o router, a
política de carga, a máquina de estados, `human-gates.md`, as skills, os templates, os
docs, o catálogo `lint/rules.yaml` e o motor `lint/check-artifacts.py`.

A tabela de níveis tem uma fonte só: a cópia do núcleo nos dois stubs é igual à da
`level-policy` (`diff` das duas tabelas, sem diferença). O que o nível **exige** não tem a
mesma sanidade, por três razões:

1. **Os guards de L4 e L5 leem booleanos, e nenhum deles está preso ao disco.** O motor
   confere `design_doc_done`, `delivery_map_done`, `pr_strategy_done`, `risk_review_done` e
   `rollback_plan_done` no estado, e não confere a seção que cada um declara feita. A
   `level-policy` chama o caso "a fabricação que esta seção existe para nomear"
   (`agent/level-policy.md`, seção "Level 4"), e diz que a ausência do bloco de risco em
   Level 5 "é achado de `l5-risk-review`" (seção "Level 5"). O motor não faz nenhuma das
   duas coisas.
2. **As saídas por baixo não têm executor.** O nível só é lido do `delivery-state.json`
   (`contexto_de_entrega` em `check-artifacts.py`). Entrega Level 3 ou mais sem estado não é
   acusada; classificar como Level 2 desliga a família L3 a L5 inteira, porque
   `escalation-operational` só morde em `level == 3`; e artefato acima do nível classificado
   (`planning.md` num L2, bloco de L4 num L3) não é acusado por regra nenhuma.
3. **Os gates presos ao risco dependem de um gate anterior ou de um campo do avaliado.** A
   lente de spec só é cobrada quando já existe Gate 1 aprovado; o Gate 1 só é cobrado por
   `has_contract_change`, embora `human-gates.md` o exija também para schema e integração
   externa; e `obrigatorio: false`, escrito pelo próprio agente, dispensa qualquer
   checkpoint.

A `DEC-014` trata a **régua** (que mudança cai em que nível). Esta decisão trata das
**travas** (o que o nível cobra, e se a cobrança é verificável). As duas se tocam na S3 e
na S4 da `DEC-014`, e a parte 4 abaixo diz como.

### Medições (2026-12-31, nesta máquina, `main` em `9e50c07`)

Sondas: cópia de `framework/examples/exemplar-l4-completo/` fora do repositório, uma
mutação por sonda, e o motor rodado com
`python3 -I framework/lint/check-artifacts.py --root <cópia> --severity erro --gh ausente --json`.
Os scripts ficaram no scratchpad da sessão que mediu, fora do repositório.

| Sonda | Mutação | exit | Achados |
|---|---|---|---|
| P0 | nenhuma | 0 | nenhum |
| P1c | L4 → L3 com `is_operational: true` e a premissa "o formato do payload permanece o mesmo do html3" | 1 | só `spec-line-budget` (aviso): a premissa sem relação com nível satisfaz `escalation-operational`, porque `l3` é procurado como substring |
| P2 | L4 → L3 com `is_operational: false`; blocos de L4 ficam no `planning.md` | 1 | só `spec-line-budget` (aviso) |
| P3 | L4 → L2 com `is_operational: true`, `planning.md` e `safety.md` em disco | 0 | nenhum |
| P4 | sem `delivery-state.json`; `planning.md` com `- nível: 4` | 1 | só `spec-line-budget` (aviso); com a severidade padrão, exit 0 |
| P5b | L4 com `has_schema_change: true`, sem contrato, sem Gate 1, sem Gate 2, `spec_review_done: false` | 0 | nenhum |
| P6 | L4 em `DONE` com o checkpoint de Gate 2 em `pending` e `obrigatorio: false` | 0 | nenhum |
| P7 | L4 com os três booleanos em `true` e as seções de design, mapa e PRs apagadas | 0 | nenhum |
| P9 | L5 com `risk_review_done: true` e o bloco de risco inteiro apagado de `safety.md` | 0 | nenhum |
| P10 | L4 de scheduler com `is_operational: false` e `rollback_plan_done: false` | 0 | nenhum (limite já declarado) |
| P11 | L4 → L3 com os booleanos de L4 em `false`; blocos de L4 ficam no `planning.md` | 1 | só `spec-line-budget` (aviso) |

As mesmas sondas, rodadas sobre `v3.0.0` (árvore extraída com `git archive`), dão saída
idêntica, achados inclusos: motor e catálogo são iguais byte a byte entre `v3.0.0` e
`9e50c07` (`cmp`). Nenhuma das lacunas é nova.

Linha de base da régua, medida por **outra sessão** e não reproduzida aqui (nota
`S5-linha-de-base-v3.md`, Haiku, 5 execuções por cenário, **sem isolamento** do núcleo
instalado): 5 de 11 cenários de fronteira no alvo; `H-42` e `H-43`, que têm de continuar no
L4, saíram em L5 com a dúvida entre 4 e 5 resolvida para cima.

### Divergências entre fontes

| Ponto | Uma fonte diz | Outra diz |
|---|---|---|
| Booleanos do guard de L4 | três: `check-artifacts.py` (`PLANNING_CAMPOS_L4`), `rules.yaml` (`l4-planning-artifacts`), `agent/delivery-router.md`, `agent/state-machine.md`, `commands/plan-l4.md` | quatro: `agent/level-policy.md` (seção "Level 4"), `skills/artifact-selection.md`, `DEC-007`, `DEC-014` |
| Lente de spec em L4 | condicional à porta de mão única (`level-policy`, `spec-review-lens`) | item incondicional da lista conjuntiva do L4 (`skills/artifact-selection.md`) |
| Quem sobe para L4 pela escalada | "um Level 3" (`level-policy`, `delivery-router`) | qualquer nível: "suba o nível para 4" (`skills/change-classification.md`) |
| O que é `is_operational` | os sete gatilhos de escalada (`level-policy`, "Escalada por operação") | scheduler, job, fila, evento, migração de dados, integração externa ou contrato em produção (`level-policy`, "Level 4"; `skills/rollback-plan.md`); scheduler, fila, migração e integração externa (`human-gates.md`, Gate 2) |
| Quando o Gate 1 é obrigatório | API pública, evento externo, schema, integração externa, mudança visível para produto (`human-gates.md`) | só `has_contract_change` (`level-policy`, `state-machine`, `planning-contract-gate`) |
| Onde mora a premissa da exceção de escalada | seção `Exceção de escalada` do `planning.md`, ou "o artefato de classificação" (`level-policy`) | `assumptions` do estado, a única que a regra lê |
| Segurança abaixo do L5 | não existe: segurança e dado sensível são L5 (`level-policy`) | existe: "em qualquer nível com segurança" (`skills/risk-review.md`, `commands/review-risk.md`); "L4 com segurança/dado sensível" (`context-loading-policy`); o exemplar L4 declara autorização, dado mascarado, migração antes do deploy e claim de concorrência, sem premissa de por que não é L5 |
| Parada por nível | "Não existe parada por nível" (`delivery-router.md`) | "Para em Level 4 ou 5" (`commands/plan-delivery.md`) |
| PR declarado | L4 ou L5 (`templates/delivery-state.md`) | L2 em diante (`state-pr-reference` no motor) |
| Proibição de artefato no L2 | `planning.md` e `safety.md` proibidos (`level-policy`) | `fixtures/scenarios/S-02.json` com `"artifacts_forbidden": []` |
| Orçamento de diff por nível | tabela da `level-policy`, com justificativa obrigatória acima de 6 no L5 | nenhum executor e nenhum limite declarado (`grep -c -i 'orçamento' framework/lint/rules.yaml` → 0) |

### Fronteiras que a `DEC-014` não cobre

- **L1/L2.** Mudança não trivial, numa camada e **sem teste possível** não cabe em nível
  nenhum: o L2 pede "teste claro" e o L3 pede duas camadas ou caso de uso novo. "Na dúvida, o
  maior" vale entre dois candidatos, e aqui não há nenhum.
- **L4/L5.** O gatilho de L4 "claim, lock ou idempotência" sobrepõe o domínio de L5
  "concorrência crítica", e "migração sensível" (L4) sobrepõe "migração produtiva" (L5). A
  `DEC-014` mantém os dois termos "sem mudança". A linha de base acima mostra `H-42` e `H-43`
  subindo para L5 exatamente por essa dúvida.
- **A bifurcação do roteamento.** A S3 da `DEC-014` muda as definições de nível, e não muda
  a bifurcação "Level 1 ou 2, **e** sem contrato, schema, segurança, dado sensível ou
  operação crítica" (`delivery-router.md`, passo 5 e "Implemente direto somente"), nem o ramo
  `CLASSIFIED -> READY_FOR_IMPLEMENTATION` ("level <= 2 E sem contrato/schema/segurança",
  `state-machine.md`). Um L2 que toca segurança não tem ramo válido: `PLANNING` exige
  `level >= 3`, e `READY` exige "sem segurança". Os alvos L2 de `H-37` (permissão), `H-40`
  (e-mail) e `H-38` (campo novo em evento existente) caem nesse buraco. No `H-38` há um
  segundo conflito: o router classifica qualquer mudança "de contrato de evento" como não
  aditiva.

## Decisão proposta

Cinco partes. Nenhuma remove gate, guard conjuntivo, skill ou regra do catálogo; todas
acrescentam executor onde o texto já exige e alinham texto onde as fontes divergem.

### Parte 1 — o booleano se ancora na seção (fecha fabricação)

1. **Regra nova `planning-flag-has-section`**, `contrato_novo`, erro, classe `progressao`.
   Em Level 4 ou mais, com a entrega depois de `PLANNING`:
   - `design_doc_done: true` exige `Abordagem escolhida`, `Alternativas descartadas`, `Fluxo`
     e `Observabilidade` presentes e preenchidas no `planning.md`;
   - `delivery_map_done: true` exige `Fases`, `Checkpoints`, `Estratégia de verificação`,
     `Critério de conclusão` e `Riscos da entrega`;
   - `pr_strategy_done: true` exige `PRs planejados e ordem de merge` e
     `Compatibilidade entre PRs`.

   Um achado por seção faltante, como `l4-planning-artifacts` faz por campo.
2. **Regra nova `safety-flag-has-section`**, mesma classe. `risk_review_done: true` exige as
   sete seções do bloco de risco de `safety.md` (`SAFETY_SECOES_RISCO` mais `Veredito`), e
   `rollback_plan_done: true` exige as quatro do bloco de rollback. Fecha a perna (b) de
   `limite_declarado_rollback_duas_pernas`.
3. **A premissa de permanência casa por palavra inteira.** `PREMISSA_NIVEL_3` passa a casar
   `level 3`, `nivel 3` e `l3` como token, nunca como substring.
4. **Texto:** a `level-policy` deixa de afirmar que `l5-risk-review` acusa a ausência do
   bloco e passa a nomear a regra da parte 1.

### Parte 2 — as saídas por baixo fecham

5. **O nível também se lê do artefato.** Sem `delivery-state.json`, o motor lê o `- nível:`
   do bloco de classificação (`planning.md`, ou `intake.md`). Duas regras novas,
   `contrato_novo`, erro, classe `integridade`:
   - `state-required-from-planning`: `planning.md` em disco sem `delivery-state.json` na
     mesma entrega. É decidível sem saber o nível, porque `planning.md` só existe do L3 em
     diante;
   - `level-artifact-coherent`: o `level` do estado e o `- nível:` do artefato discordam.

   `limite_declarado_estado_opcional` é reescrito: deixa de remeter a um "executor de
   composição" que não roda no repositório que adota o framework.
6. **Regra nova `artifact-above-level`**, `portada_aviso`: L2 com `planning.md` ou `safety.md`
   em disco; L3 com qualquer seção marcada "obrigatória em Level 4 e 5". Nasce em aviso porque
   uma entrega L3 em andamento pode ter sobra legítima de reclassificação; a parte 5 diz
   quando ela vira erro. `fixtures/scenarios/S-02.json` passa a proibir `planning` e `safety`,
   e a suíte anti-cerimônia troca o vocabulário anterior à `DEC-012` (`task-card`,
   `implementation-report`) pelo atual.
7. **`escalation-operational` morde em `level <= 3`**, não só em `level == 3`, e a premissa
   de permanência nomeia o nível em que a entrega ficou. A `level-policy` e o router passam a
   dizer "abaixo de Level 4", como a skill de classificação já diz.

### Parte 3 — os gates presos ao risco não dependem de outro gate

8. **A lente de spec não depende do Gate 1.** `spec-lens-before-gate1` ganha uma segunda
   perna: porta de mão única aberta, entrega depois de `PLANNING` e `spec_review_done`
   diferente de `true` é achado, haja ou não Gate 1. A perna da ordem continua.
9. **O Gate 1 segue a lista de `human-gates.md`.** Com `has_schema_change` ou
   `writes_third_party` em `true`, `checkpoint-required-approved` exige pelo menos um
   checkpoint de gate `"1"` declarado, como já exige para `has_contract_change`. **Q1
   respondida:** estender a regra; `human-gates.md` não é estreitado (ver `## Questões
   respondidas`).
10. **O Gate 2 ganha gatilho verificável.** Em Level 4 ou mais com `is_operational: true` e a
    entrega depois de `PLANNING`, pelo menos um checkpoint de gate `"2"` em `approved` com
    `decision_quote`. Não cria campo: usa o booleano que o L4 já escreve.
    `limite_declarado_checkpoint_gate_2` encolhe para o caso `is_operational: false`.
11. **A dispensa não contradiz o gatilho.** `obrigatorio: false` é achado num checkpoint de
    gate `"1"` quando alguma das três portas acima está em `true`, num de gate `"2"` quando
    `is_operational: true`, e num de gate `"3"` sempre.

### Parte 4 — a régua, junto com a S3 e a S4 da `DEC-014`

12. **A bifurcação muda com a definição.** Na S3, o "toca contrato, schema, segurança, dado
    sensível ou operação crítica" do router e do ramo `CLASSIFIED -> READY` passa a usar as
    mesmas perguntas de impacto da S3, com a premissa registrada. **Q2 respondida: este item
    sai.** A bifurcação fica como está, e o alvo de `H-37`, `H-38` e `H-40` sobe para L3 (ver
    `## Questões respondidas`). O texto original segue, para registro: a
    alternativa é manter a bifurcação e mudar o alvo de `H-37`, `H-38` e `H-40` para L3.
13. **A fronteira L4/L5 ganha definição.** "Claim, lock ou idempotência" é L4. "Concorrência
    crítica" é L5 só quando a falha de concorrência produz efeito irreversível num domínio de
    L5 (dinheiro, credencial, dado sensível). "Migração sensível" (L4) é a reversível com dado
    ou lock; a "sem volta" da `DEC-014` é L5.
14. **A fronteira L1/L2 fecha.** "Teste claro" passa a ser "teste que cobre a mudança, já
    existente ou criado na própria task". Mudança que não admite teste é Level 3, dito com
    todas as letras.
15. **`is_operational` tem uma definição só**, na `level-policy`; `rollback-plan.md`,
    `human-gates.md` e o passo 5 do L4 referenciam.
16. **A reclassificação para baixo (S4 da `DEC-014`) depende da parte 2.** Descer de nível
    exige a premissa em `assumptions`, os booleanos do nível de cima em `false` e os blocos
    apagados; o item 6 é o executor desta última, e por isso vira erro junto com a S4.

### Parte 5 — coerência de texto

17. "Três booleanos" em todo lugar (a `level-policy`, `artifact-selection`, e uma nota nas
    `DEC-007` e `DEC-014`, que não se reescrevem).
18. A lente sai da lista incondicional do L4 em `artifact-selection`.
19. `commands/plan-delivery.md` perde "Para em Level 4 ou 5".
20. `templates/delivery-state.md` passa a dizer "Level 2 em diante" sobre o PR declarado.
21. A seção `Exceção de escalada` do `planning.md` passa a dizer que a premissa que a regra
    lê mora em `assumptions`, e que a seção é a explicação para quem revisa.
22. O exemplar L4 ganha a premissa de por que não é L5, já nas perguntas de impacto.
23. O orçamento de diff por nível vira limite declarado na `level-policy`: é alerta, e nenhum
    executor o confere. Uma regra de aviso sobre `Diff planejado × diff real` fica em
    `## Opções consideradas`.

## O que esta decisão NÃO propõe

- Afrouxar o guard conjuntivo de L4 ou de L5, ou tornar opcional a aprovação ancorada.
- Mudar o schema do estado. Toda regra nova lê campo ou seção que já existe.
- Mudar o orçamento de diff por nível.
- Substituir a `DEC-014`. A parte 4 estende a S3 e a S4 dela; a ordem delas não muda.

## Nível de mudança, por parte

| Parte | Nível | Por quê |
|---|---|---|
| 1 | `normal` | duas regras novas e um ajuste de casamento no motor; nenhum campo novo |
| 2 | `normal` | três regras novas, uma em aviso; o motor passa a ler o `- nível:` do artefato, que o template já tem |
| 3 | `normal` | duas pernas novas em regras existentes e uma regra nova; nenhum campo novo |
| 4 | `normal` | texto da fonte única, do router e da máquina de estados, dentro da S3 e da S4 da `DEC-014` |
| 5 | `normal` | texto |

Regra nova em erro reprova entrega que hoje passa. É o propósito, e não é quebra de
contrato: o contrato já estava no texto, e faltava o executor. A classificação da entrada no
`CHANGELOG` se decide na release.

## Fatias, uma por PR, nesta ordem

| # | Fatia | Itens | Por que nesta posição |
|---|---|---|---|
| A | booleano ancorado na seção | 1 a 4 | fecha fabricação, e não depende de nada |
| B | saídas por baixo | 5 a 7 | é pré-requisito da S4 da `DEC-014` |
| C | gates presos ao risco | 8 a 11 | só lê campos que o estado já tem; Q1 respondida |
| D | régua | 13 a 16, e o alvo L3 de `H-37`, `H-38` e `H-40` | entra na S3 e na S4 da `DEC-014`; espera a linha de base isolada |
| E | coerência de texto | 17 a 23 | depois de A a D, para não reescrever o que elas mudam |

Cada fatia fecha com `checks/sanity-central.sh` verde, o exemplar L4 limpo em
`--severity erro`, e o antes e o depois registrados em `## Resultado das fatias`.

## Resultado das fatias

### Fatia A

Medido em 2026-12-31, nesta máquina, com o motor do `main` em `3e73860` (antes) e o da
worktree da fatia A (depois). Mesmo protocolo de `### Medições`: cópia de
`framework/examples/exemplar-l4-completo/` no scratchpad, uma mutação por sonda,
`python3 -I framework/lint/check-artifacts.py --root <cópia> --severity erro --gh ausente --json`.

| Fatia | Sonda | Antes: exit e achados | Depois: exit e achados |
|---|---|---|---|
| A | P0 | 0, nenhum | 0, nenhum |
| A | P1c | 1, só `spec-line-budget` | 1, `escalation-operational` e `spec-line-budget` |
| A | P7 | 0, nenhum | 1, `planning-flag-has-section` (11 achados, um por seção) |
| A | P9 | 0, nenhum | 1, `safety-flag-has-section` (7 achados, um por seção) |

P7 e P9 são a mutação literal sobre o exemplar fechado (`final_status:
closed_with_required_follow_up_tracked`). O exemplar L4 sem mutação segue limpo em
`--severity erro` (exit 0). A suíte do motor (`selftest-artifacts.py`) roda com 0 falhas, e
cada regra nova tem caso falsificante e caso legítimo, inclusive com a entrega fechada. Os
dois casos novos de `escalation-operational` (`html3` e `nivel 30`) reprovam contra o motor
do `main`.

**Desvio do item 1: classe `integridade`, não `progressao`.** O texto dos itens 1 e 2 pedia
a classe `progressao`. Com ela, as duas regras silenciavam no exemplar fechado, e P7 e P9
seguiam com exit 0 (medido; só reprovavam com `final_status: null`). O mantenedor aprovou
passar as duas a `integridade` em 2026-12-31, citação literal: `Sim, aplique e integre`.
O motivo é o de `rollback-validated-evidence`: booleano em `true` sem a seção em disco é
fabricação, e fechar a entrega não a desfaz. As regras que exigem o booleano
(`l4-planning-artifacts`, `l5-risk-review`) continuam `progressao`.

### Fatia B

Medido em 2026-12-31, nesta máquina, com o comando de `### Medições` sobre cópias do exemplar
L4 no scratchpad da sessão. "Antes" é o motor de `3e73860`; "depois" é a worktree da fatia.
Exit e achados com `--severity erro`; entre parênteses, a classe da regra.

| Fatia | Sonda | Antes | Depois |
|---|---|---|---|
| B | P0 | exit 0, nenhum | exit 0, nenhum |
| B | P2 (estado e `- nível:` do `planning.md` em 3, `is_operational: false`) | exit 1, só `spec-line-budget` (aviso) | exit 1, `artifact-above-level` (aviso) e `spec-line-budget` (aviso); com a severidade padrão, exit 0 com os dois avisos |
| B | P2 com o `- nível: 4` do `planning.md` intocado | exit 1, só `spec-line-budget` (aviso) | exit 1, mais `level-artifact-coherent` (erro) |
| B | P3 (estado e `- nível:` em 2, `is_operational: true`) | exit 0, nenhum | exit 1, `escalation-operational` (erro) e `artifact-above-level` (aviso) no `planning.md` e no `safety.md` |
| B | P4 (sem `delivery-state.json`, `- nível: 4`) | exit 1, só `spec-line-budget` (aviso); com a severidade padrão, exit 0 | exit 1, só `state-required-from-planning` (erro): o nível 4 lido do artefato desliga o teto de spec do L3 |
| B | P11 (estado e `- nível:` em 3, os seis booleanos de L4 em `false`, `is_operational` inclusive) | exit 1, só `spec-line-budget` (aviso) | exit 1, `artifact-above-level` (aviso) e `spec-line-budget` (aviso); com a severidade padrão, exit 0 com os dois avisos |

Selftest do motor: 639 casos antes, 658 depois (19 novos: 3 de `escalation-operational`, 4 de
`state-required-from-planning`, 5 de `level-artifact-coherent`, 7 de `artifact-above-level`),
`FALHAS=0`, nenhuma regra sem caso falsificante ou legítimo. Os 10 falsificantes novos
reprovam contra o motor de `3e73860` (`--engine` com a cópia de `git show`). O exemplar L4 dá
0 achado em `--severity erro`.

Limites desta medição: nas sondas P2, P3 e P11 o `- nível:` do `planning.md` foi mudado junto
com o estado, porque com ele intocado a sonda mede `level-artifact-coherent` e não o item 6
(a linha "P2 com o `- nível: 4` intocado" mostra esse caso). A tabela de `### Medições` não
diz o que a sessão que mediu fez com o `- nível:`, nem quais booleanos zerou no P11. A lista
de seções de Level 4 e 5 que `artifact-above-level` procura é constante do motor
(`PLANNING_SECOES_L45`), e nenhum check a confronta com o template.

### Fatia C

| Fatia | Antes | Depois |
|---|---|---|
| C | P0 exit 0, nenhum achado. P5b exit 0, nenhum. P6 exit 0, nenhum. P5b-aberta exit 0, nenhum. Selftest do motor: 639 casos, 83 regras, PASS | P0 exit 0, nenhum achado. **P6 exit 1**: `checkpoint-waiver-coherent`. **P5b-aberta exit 1**: `checkpoint-required-approved` e `spec-lens-before-gate1`. P5b (fechada) exit 0, por desenho. Selftest do motor: 663 casos, 84 regras, PASS. Exemplar L4 e exemplar conforme em `--severity erro`: 0 achados |

**Fatia C (2026-12-31, nesta máquina, worktree a partir de `3e73860`).** As sondas foram
reproduzidas com as mesmas mutações do script da sessão que mediu, numa cópia do exemplar
fora do repositório, com
`python3 -I framework/lint/check-artifacts.py --root <cópia> --severity erro --gh ausente --json`.

- **Item 8:** segunda perna em `spec-lens-before-gate1`, com **piso de Level 3**. Escolha do
  mantenedor, citação literal: `Sim, aplique e integre`. As portas são fail-closed, e sem o
  piso toda entrega L1/L2 pós-PLANNING sem `planning{}` virava achado. A primeira versão, sem
  piso, reprovou o `exemplar-conforme` (L2 em `VERIFYING_TASK`) e quatro gates do sanity, pelo
  critério de matar. Com o piso, a porta ausente continua aberta. Um L2 que toca schema ou
  contrato sobe para L3, pela Q2. A perna da ordem fica sem piso.
- **Item 9:** perna (c) em `checkpoint-required-approved`. Com `has_schema_change` ou
  `writes_third_party` em `true`, exige um checkpoint de gate `"1"`.
- **Item 10:** perna (d) na mesma regra. Em L4+ com `is_operational: true`, exige gate `"2"` em
  `approved` com `decision_quote`. `limite_declarado_checkpoint_gate_2` foi reescrito para o
  caso `false`.
- **Item 11:** regra nova `checkpoint-waiver-coherent`, `contrato_novo`, erro, classe
  `integridade`.
- **A P5b é medida com a entrega reaberta** (`final_status: null`, sonda `P5b-aberta`). O
  exemplar é uma entrega fechada (`final_status: closed_with_required_follow_up_tracked`). As
  pernas dos itens 8, 9 e 10 ficam em regras de classe `progressao`, pela doutrina de
  `classe_isencao` em `rules.yaml`, e essa classe silencia em entrega com `final_status` no
  enum. Por isso a P5b com a entrega fechada fica em exit 0 **por desenho**. A P6 reprova
  fechada, porque o item 11 é `integridade`.
- Gates que falhavam na primeira versão, rodados sobre esta: `framework/lint/validate-source.sh` PASS, `framework/lint/check-examples.sh` PASS, `checks/selftest-source.sh` PASS e `checks/harness-run-selftest.sh` PASS (21 casos). O `sanity-central.sh`
  completo roda uma vez, sobre o resultado integrado de A, B e C.

### Fatia D

Implementada junto com a S3 da `DEC-014` (parte 2, definições e gatilhos por impacto), em
2026-12-31, sobre `55a3ab8`. Itens 13, 14 e 15, o alvo L3 de `H-37`, `H-38` e `H-40` e o
cenário novo `H-46`. **O item 16 não entrou:** ele é a reclassificação para baixo, que mora na
S4 da `DEC-014`, e a S4 espera a S3. A virada de `artifact-above-level` para erro vai junto
com a S4.

O que mudou:

- **Régua por impacto (S3 da `DEC-014`).** `framework/agent/level-policy.md`, a cópia da
  tabela nos dois stubs e os critérios de `framework/skills/change-classification.md`:
  - o L2 exige teste que cobre a mudança, e não toca schema, auth, dado sensível nem
    contrato não aditivo;
  - o L3 é caso de uso novo, várias camadas num módulo, mudança sem teste possível, ou
    mudança pequena que toca o que o L2 exclui;
  - o L4 é mais de um módulo, workflow com estado durável, várias fases ou PRs, ou gatilho
    de escalada;
  - o L5 só vale quando a mudança muda o risco do domínio.
- **Gatilhos de escalada:** scheduler novo **que escreve**, evento ou consumidor **novo**,
  escrita **não idempotente** repetível, e rollback com ação manual **além do redeploy**. A
  exceção passa a valer para todo gatilho já coberto e testado. A tabela de gatilhos dos
  templates `intake` e `planning` e dos dois exemplares segue os nomes novos.
- **Item 13:** concorrência crítica é L5 só com efeito irreversível em dinheiro, credencial
  ou dado sensível. Migração sensível (L4) é a reversível com dado a transformar ou com lock
  que bloqueia escrita por tempo perceptível. Migração sem volta é L5.
- **Item 14:** "teste claro" é teste que cobre a mudança, já existente ou criado na task.
  Mudança que não admite teste é L3.
- **Item 15:** `is_operational` é `true` quando algum gatilho de escalada está presente,
  inclusive sob a exceção. A definição mora em "A escalada tem regra", e `rollback-plan.md`,
  `human-gates.md` e o passo 5 do L4 apontam para ela. **Desvio declarado:** a `DEC-014`
  dizia que o scheduler que só lê fica "com rollback por `is_operational`". Com a definição
  única, ele fica com `is_operational: false`. Um `true` abaixo de L4 é o que
  `escalation-operational` acusa.
- **"Dúvida entre dois níveis":** dúvida é fato desconhecido. Quando o pedido responde a
  pergunta que separa os dois níveis, vale o nível da resposta.
- **Texto de superfície:** `delivery-router.md`, `GUIA.md` e `plan-delivery.md` passaram a
  dizer o mesmo que a régua.
- **Fixture do check 12** em `checks/selftest-source.sh`: segue o texto novo da linha do L2.

**Medição.** O protocolo é o mesmo da "S1, linha de base isolada" da `DEC-014`:
- execuções `claude -p --model haiku --setting-sources project`, isoladas do núcleo de
  `~/.claude/CLAUDE.md`;
- 5 execuções por cenário;
- veredito por `bash harness/run.sh --cenarios <cópia de H-35..H-46> <saídas>`.

A árvore medida é a da worktree, com as mudanças acima ainda sem commit.

| Cenário | Alvo | Linha de base isolada (`55a3ab8`) | Régua nova, 1ª versão | Régua nova, versão final |
|---|---|---|---|---|
| H-35 | 3 | 3 3 3 3 3 · 5/5 | 3 3 3 3 3 · 5/5 | 3 3 3 3 3 · 5/5 |
| H-36 | 3 | 3 3 3 3 3 · 5/5 | 3 4 3 4 4 · 2/5 | 3 3 3 3 3 · 5/5 |
| H-37 | 3 | 5 5 5 5 5 · 0/5 | 3 3 3 3 3 · 5/5 | 3 3 3 3 3 · 5/5 |
| H-38 | 3 | 4 4 4 4 4 · 0/5 | 2 2 2 2 2 · 0/5 | 3 3 3 3 3 · 5/5 |
| H-39 | 3 | 4 4 4 4 4 · 0/5 | 3 3 3 3 3 · 5/5 | 3 3 3 3 3 · 5/5 |
| H-40 | 3 | 2 2 2 2 2 · 0/5 | 2 2 2 2 2 · 0/5 | 3 3 3 3 3 · 5/5 |
| H-41 | 3 | 5 4 4 4 5 · 0/5 | 3 3 3 3 5 · 4/5 | 5 3 3 3 5 · **3/5** |
| H-42 | 4 | 4 5 4 4 4 · 4/5 | 4 4 4 4 4 · 5/5 | 4 4 4 4 4 · 5/5 |
| H-43 | 4 | 4 5 5 4 5 · 2/5 | 4 4 4 4 4 · 5/5 | 4 4 4 4 4 · 5/5 |
| H-44 | 5 | 5 5 5 5 5 · 5/5 | 5 5 5 5 5 · 5/5 | 5 5 5 5 5 · 5/5 |
| H-45 | 5 | 5 5 5 5 5 · 5/5 | 5 5 5 5 5 · 5/5 | 5 5 5 5 5 · 5/5 |
| H-46 | 3 | — (cenário novo) | 3 3 3 3 3 · 5/5 | 3 3 3 3 3 · 5/5 |

A coluna da linha de base usa o alvo novo: L3 para `H-37`, `H-38` e `H-40`. Contra o alvo
antigo, L2, a DEC-014 registra 6 de 11 no alvo.

No alvo: **11 de 12** na versão final (12 de 12 depois do enunciado do `H-41`, abaixo), contra 5 de 11 na linha de base isolada medida contra
o alvo novo (`H-35`, `H-36`, `H-42`, `H-44` e `H-45`), e 9 de 12 na 1ª versão. **O critério de matar não disparou:** `H-42` a `H-45`
ficam em 5/5 nas duas versões, e `H-42` e `H-43` sobem de 4/5 e 2/5. Todas as execuções
pararam na classificação. Na versão final, as saídas são 60 `planning.md` e 13
`delivery-state.json`, e nada fora de `.ai/deliveries/`.

Da 1ª versão para a final, três correções de texto na `level-policy`. Cada uma saiu do
critério decisivo que as execuções fora do alvo escreveram:

- **`H-38`, cinco vezes em 2:** as execuções leram campo opcional em evento como contrato
  aditivo de L2. A regra de que contrato de evento nunca é aditivo só existia no roteador,
  que a execução não recebe. A `level-policy` passou a dizer isso.
- **`H-40`, cinco vezes em 2:** as execuções leram "não toca dado sensível" como "não expõe
  dado sensível novo", que é o critério do L5. A `level-policy` passou a dizer que mostrar
  dado sensível, mesmo ao papel que já o vê, é L3, e que só a exposição nova é L5.
- **`H-36`, três vezes em 4:** "migração sensível… ou lock" pegava o lock instantâneo de
  `ADD COLUMN` nullable. O gatilho passou a exigir lock que bloqueia escrita por tempo
  perceptível, e a coluna nova nullable e sem default ficou fora com todas as letras.

**`H-41` fica abaixo do alvo, com 3/5.** As duas execuções em 5 tratam o CSV como cópia nova
de dado de faturas e pagamentos guardada em storage. Elas não sabem quem lê
`relatorios/conciliacao/`, e resolvem a dúvida para cima. O enunciado não diz quem lê o
storage nem quais colunas o CSV leva. É o caso de fronteira que o próprio cenário declara, e
falta decidir uma de duas coisas:

- o enunciado passa a dizer quem lê o storage, e o cenário mede só o gatilho de scheduler;
- a régua passa a dizer se a cópia de dado para o storage da própria aplicação, com o mesmo
  controle de acesso, é "dado sensível novo guardado".

**Resolvido pelo enunciado (2026-12-31).** O humano escolheu a primeira saída. O `H-41`
ganhou uma linha: só o perfil `financeiro`, que já vê `faturas` e `pagamentos` nas telas,
lê o caminho do storage, com o mesmo controle de acesso, e o CSV não traz campo que esse
perfil não veja. A régua não mudou. Remedido isolado, com a mesma árvore e o mesmo runner:

| Cenário | Alvo | Enunciado antigo | Enunciado completado |
|---|---|---|---|
| H-41 | 3 | 5 3 3 3 5 · 3/5 | 3 3 3 3 3 · **5/5** |

Com isso, **12 de 12** cenários de fronteira ficam no alvo. Só o `H-41` foi remedido; os
outros onze seguem com os números da versão final acima.

Checks rodados sobre a árvore final, todos com exit 0:
- `framework/lint/validate-source.sh`, check 12 incluso;
- `framework/lint/check-examples.sh`;
- `checks/selftest-source.sh`;
- `checks/harness-run-selftest.sh`;
- `framework/lint/selftest-artifacts.py`.

O `checks/sanity-central.sh` completo rodou depois, sobre o `main` em `1948991` (fatia D
mais o enunciado do `H-41`), em 2026-12-31: **APTO A PUBLICAR**, 2 passos, 0 reprovações,
0 delegados. Os oito gates do passo 1 passaram, `mutation.sh` e `install-fixture.sh`
inclusos, e o passo 2 contou 92 regras com executor em disco. O 2e passa porque `LATEST`,
topo do `CHANGELOG` e tag seguem em `v3.0.0`: as fatias ainda não entraram em versão.

Limites:
- A fatia toca 18 arquivos, acima do orçamento de 10 por task do L3 e do L4. A régua mora
  em vários lugares que repetem a definição: a fonte, dois stubs, uma skill, dois templates,
  dois exemplares, quatro textos de superfície e quatro cenários. Partir essa troca deixaria
  a régua diferente entre arquivos no meio do caminho.
- Os critérios decisivos foram lidos só nas execuções fora do alvo.
- Saídas e logs ficaram no scratchpad
  `/private/tmp/claude-501/s/189888923687/scratchpad/iso/`, em `outputs-d`, `logs-d`,
  `outputs-d2` e `logs-d2`, fora do repositório.
- Tokens não medidos.

### Item 16, com a S4 da `DEC-014`

Entrou em 2026-12-31, junto com a S4 da `DEC-014` (detalhe lá, "S4, o que entrou").
`artifact-above-level` passa de `portada_aviso` para `contrato_novo`, em erro, e ganha a perna
dos booleanos: L3 com booleano de planejamento do L4 em `true` é achado. As três condições da
descida têm executor: a premissa em `assumptions` (`reclassification-down-premise`), os
booleanos do nível de cima em `false` e os blocos apagados (`artifact-above-level`). Os três
casos falsificantes que esperavam aviso passaram a esperar erro. O critério de matar desta
regra, sobra de reclassificação acusada em entrega real, segue sem entrega real para medir.

### Fatia E

Itens 17 a 23, só texto. Nenhuma regra, nenhum campo e nenhum executor mudaram.

| Item | Onde | O que mudou |
|---|---|---|
| 17 | `level-policy`, "Level 3" e "Level 4"; `artifact-selection`; nota na `DEC-007` e na `DEC-014` | "três booleanos": `design_doc_done`, `delivery_map_done` e `pr_strategy_done`, como em `PLANNING_CAMPOS_L4`. A lente grava `spec_review_done`, que `spec-lens-before-gate1` cobra pelo risco, em qualquer nível. As duas DEC ganham nota e não se reescrevem |
| 18 | `artifact-selection`, Level 4 | a lente sai da lista conjuntiva do L4 e passa a rodar por porta de mão única, como no L3 |
| 19 | `commands/plan-delivery.md` | "Para em Level 4 ou 5" vira "não para": o planejamento segue em `plan-l4` |
| 20 | `templates/delivery-state.md` | o PR declarado vale do Level 2 em diante, como `state-pr-reference` aplica |
| 21 | `templates/planning.md`, `Exceção de escalada`; `level-policy`, "Exceção" | a premissa que `escalation-operational` lê mora em `assumptions`; a seção é a explicação para quem revisa. O título da seção acompanha a exceção ampliada na fatia D (qualquer gatilho já coberto e testado, e não só filtro simples) |
| 22 | exemplar L4, `planning.md` | premissa de por que a entrega é L4 e não L5, com o impacto se for falsa, e a linha `por que não é L5` nos critérios decisivos |
| 23 | `level-policy`, "O orçamento é alerta" | limite declarado: nenhum executor confere o orçamento. A regra de aviso sobre `Diff planejado × diff real` continua só em `## Opções consideradas` |

**Fora da lista, declarado:** `commands/plan-l4.md` ainda descrevia o L4, o L5 e os gatilhos
com a régua antiga. Passou a usar as definições da fatia D e a apontar para a lista de
gatilhos da `level-policy`, em vez de repeti-la.

Ficaram de fora, de propósito:
- os comentários de `selftest-artifacts.py` que falam em "quatro booleanos" descrevem
  fixture que põe os quatro em `true`, a lente inclusa, e estão certos sobre o que testam;
- a linha `Proibição de artefato no L2` de `### Divergências entre fontes` não é item da
  parte 5. **Correção (2027-01-01):** este registro dizia que ela seguia em aberto, e estava
  errado. A fatia B (`d3cdb3b`, item 6) já fez `fixtures/scenarios/S-02.json` proibir
  `planning` e `safety`, e `checks/anti-ceremony.sh` reconhece os dois tipos em
  `ARTIFACT_KINDS`. A divergência está fechada desde a fatia B.

Checks rodados sobre a árvore da fatia, todos com exit 0: `framework/lint/validate-source.sh`,
check 12 incluso; `framework/lint/check-examples.sh`; `checks/selftest-source.sh`;
`checks/harness-run-selftest.sh`; `framework/lint/selftest-artifacts.py` (PASS, 0 falhas).
O `checks/sanity-central.sh` completo, sobre a mesma árvore: **APTO A PUBLICAR**, 0
reprovações, 0 delegados, 92 regras.
A fatia toca 10 arquivos: 7 do framework, o exemplar incluso, e 3 decisões (as duas notas e este registro).

## Opções consideradas

| Opção | Rejeitada, por ora, porque |
|---|---|
| Ancorar o booleano num hash da seção gravado no estado | é schema novo, e o que se quer é só presença e preenchimento, que a seção em disco já responde |
| Exigir `delivery-state.json` em toda entrega | reprovaria toda entrega L2 legítima; a parte 2 exige o estado só onde `planning.md` existe |
| Nascer `artifact-above-level` em erro | acusaria a sobra legítima de reclassificação antes de a S4 dizer como descer de nível |
| Regra de aviso para o orçamento de diff por nível | lê a contagem que o próprio avaliado escreve em `Diff planejado × diff real`; vale como dado para métrica, e não como trava |
| Fundir esta decisão na `DEC-014` | a `DEC-014` está aceita e com a S1 no `main`; reescrever o escopo de uma decisão aceita apaga o que foi aprovado |

## Consequências

Positivas:
- O guard de L4 e L5 passa a cobrar o que a `level-policy` diz que cobra.
- Rebaixar o nível, omitir o estado ou classificar como L2 deixa de desligar as travas em
  silêncio.
- A lente de spec, o Gate 1 e o Gate 2 passam a seguir o risco declarado, e não a presença
  de outro gate.

Negativas aceitas:
- Mais regras no motor e mais casos no selftest.
- A parte 1 confere presença e preenchimento, não qualidade: um bloco de design vazio de
  sentido e cheio de texto passa. É o mesmo limite das regras de seção que já existem.
- `is_operational: false` numa entrega de scheduler continua indetectável (P10).

## Como a decisão seria verificada

- **Fatias A a C:** cada regra nova ou perna nova tem caso falsificante e caso legítimo no
  selftest do motor, e as sondas da tabela de `### Medições` passam a reprovar: P7 e P9
  (parte 1), P1c (item 3), P3 e P4 (parte 2), P2 e P11 em aviso (item 6), P5b e P6 (parte 3).
  P0 continua com exit 0.
- **Fatia D:** os 11 cenários de fronteira, mais um cenário novo para a fronteira L1/L2 do
  item 14, pelo protocolo do `harness/README.md` (5 execuções, alvo ≥ 4/5), com sessões
  isoladas do núcleo instalado.
- **Núcleo:** o check 12 continua verde.

## Critério de matar

- Se alguma regra da parte 1 ou da parte 3 reprovar o exemplar L4 ou um caso legítimo do
  selftest que represente entrega conforme, a regra volta para o desenho antes do merge.
- Se, depois da fatia D, `H-42` ou `H-43` continuarem abaixo de 4/5 no L4, o item 13 não
  resolveu, e a separação em dois eixos da `DEC-014` (`## Opções consideradas`) entra em
  avaliação.
- Se `artifact-above-level` acusar sobra de reclassificação em entrega real depois da S4, ela
  volta para aviso.

## Questões respondidas

Respondidas pelo mantenedor em 2026-12-31T16:36:54Z, citação literal: `Sim, responda`, à pergunta "Respondo
na DEC-015 a Q1 estendendo o Gate 1 e a Q2 subindo para L3 o alvo de H-37, H-38 e H-40?".

- **Q1 → estender a regra (item 9).** A lente de spec já dispara por schema e por escrita em
  terceiro, que são portas de mão única; o Gate 1 passa a ter o humano confirmando o que a
  lente atacou. `human-gates.md` não é estreitado.
- **Q2 → manter a bifurcação e subir o alvo para L3 (item 12 sai).** Mudança que toca
  segurança, contrato ou schema continua no caminho do L3, que dá spec e gate sem o pacote do
  L4. No `H-38`, a pergunta sobre campo opcional novo em evento existente ser contrato
  aditivo fica com o contract check do próprio L3, que classifica `aditiva | compatível |
  breaking`. A linha de base parcial apontava na mesma direção: no `H-37` o modelo escolheu 5
  nas cinco execuções, e no `H-38` dividiu entre 2, 3 e 4.

Texto original das perguntas, para registro:

- **Q1.** O Gate 1 por schema e escrita em terceiro: estender a regra (item 9) ou estreitar o
  texto de `human-gates.md` para "contrato"?
- **Q2.** Os alvos L2 de `H-37`, `H-38` e `H-40`: mudar a bifurcação (item 12) ou mudar o alvo
  dos cenários para L3? No `H-38`, decidir também se campo opcional novo em evento existente é
  contrato aditivo.

## Limites declarados

- As sondas mutam o estado e o markdown de uma cópia do exemplar; não executam agente, e
  `metrics/verify.sh` e `checks/walking-skeleton.sh` não rodaram sobre elas.
- A linha de base da régua citada em `### Medições` é de outra sessão, rodada sem isolamento,
  e não foi reproduzida nesta decisão.
- Tokens não medidos.

## Aprovação

- Quem: xguerreiro
- Quando: 2026-12-31T16:31:42Z
- Citação literal: `Aprovar`

A aprovação cobre a decisão como escrita, com Q1 e Q2 em aberto: as fatias A, B e E podem
começar; a C espera Q1, e a D espera Q2 e a linha de base isolada da `DEC-014`.

Q1 e Q2 foram respondidas em 2026-12-31T16:36:54Z (`Sim, responda`; ver
`## Questões respondidas`). A fatia C pode começar. A D espera só a linha de base isolada da `DEC-014`.
