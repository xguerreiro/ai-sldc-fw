# State machine — estados da entrega, transições e guards

> **Nível de mudança: `fundacional`.** Este arquivo é proprietário do vocabulário de
> estados citado pelo `.ai/agent/registry.md`. Alterar o conjunto de estados ou uma
> pré-condição existente exige decision-log e bump **MAIOR**; acrescentar transição nova
> sem alterar as existentes é `fundacional-aditivo`.

A entrega tem memória entre sessões em **dois** lugares: o arquivo
`.ai/deliveries/<delivery-id>/delivery-state.json`, que guarda o que o git não sabe, e o
`git log`, que guarda o que foi feito — um commit por fatia. O esqueleto canônico e as
regras de escrita estão em `.ai/templates/delivery-state.md`; a regra de conflito entre os
dois está em "Retomada", abaixo.

Este arquivo responde a duas perguntas, e só a essas duas: **quais são os estados** e
**o que tem de ser verdade antes de sair de um deles**.

## O que a consolidação da `v2.0.0` mudou nos guards, e o que ela NÃO mudou

A `v2.0.0` consolidou 19 artefatos de uma entrega Level 5 em 9. Para este arquivo isso
mudou **uma** coisa: o **nome do arquivo** que alguns guards exigem em disco. O bloco de
spec passou a morar em `planning.md`, o de rollback e o de revisão de risco em `safety.md`,
o registro de cada checkpoint em `approvals.md`, e descrição de PR, triagem e análise do
diff em `review-record-<PR-NNN>.md`.

**Nenhuma pré-condição foi removida, relaxada ou fundida.** Em particular:

- `delivery-state.json` **não mudou**: as chaves de `artifacts{}` e os onze booleanos de
  `planning{}` são **semânticos**, não nomes de arquivo, e passaram a marcar **seção** em
  vez de arquivo;
- cada gate continua sendo lido **por gate**, de `human_checkpoints{}`, item por item, com o
  campo `gate` de cada um. Consolidar os **registros** num arquivo não consolida as
  **decisões**, e nenhuma aprovação passa a valer por outra;
- o veredito da revisão de risco continua **bloqueante**, e o plano de rollback continua
  **obrigatório sempre** em Level 5.

## Estados

Exatamente estes, nesta ordem. O conjunto é o mesmo do enum `status` do esqueleto de
`.ai/templates/delivery-state.md`, que é a **fonte única** — este bloco é a vista legível
do mesmo conjunto, e os dois são confrontados por check automático no repositório do
framework.

```text
NEW
DISCOVERY
CLASSIFIED
PLANNING
WAITING_HUMAN_CHECKPOINT
TASKING
READY_FOR_IMPLEMENTATION
IMPLEMENTING_TASK
VERIFYING_TASK
PREPARING_PR
REVIEWING_PR
WAITING_HUMAN_REVIEW
MERGED_OR_ACCEPTED
CLOSEOUT
DONE
BLOCKED
BLOCKED_BY_REQUIRED_FOLLOW_UP
BLOCKED_BY_REGRESSION
```

## Transições e guards

Cada aresta carrega a sua pré-condição e um marcador de situação:

- `[ativo]` — a pré-condição está escrita **e** tem executor que a verifica;
- `[pendente: F<N>]` — a pré-condição depende de artefato ou campo que **ainda não
  existe**, e a fase que a fecha está nomeada.

**Nunca** trate `[pendente]` como se fosse `[ativo]`. Guard anunciado como ativo e
verificado por ninguém é a classe de defeito que este framework existe para não ter: na
v7.0.0 da linhagem de origem havia **7** regras `severity: erro` sem nenhum executor,
apresentando-se como gate.

```text
NEW -> DISCOVERY                                                     [ativo]
    guard: nenhum

DISCOVERY -> CLASSIFIED                                              [ativo]
    guard: artefato de discovery concluído
           (artifacts.context_discovery em done | not_required)

CLASSIFIED -> PLANNING | READY_FOR_IMPLEMENTATION                    [ativo]
    guard: level definido E risk definido
    ramo PLANNING: level >= 3
    ramo READY:    level <= 2 E sem contrato/schema/segurança

PLANNING -> WAITING_HUMAN_CHECKPOINT                                 [ativo]
    guard: existe checkpoint obrigatório com status = pending
           E spec de planejamento concluída (artifacts.spec = done E planning.md em
            disco, ou o legado spec.md numa entrega anterior à v2.0.0)
           E planning.clarification_done = true
           E SE planning.has_contract_change = true: planning.contract_check_done = true
           [EXCLUSIVO: havendo checkpoint obrigatório pendente, este é o ÚNICO ramo válido
            a partir de PLANNING, e o ramo -> TASKING fica indisponível. A checagem de
            "todos aprovados" mora na aresta que SAI da sala de espera; se entrar nela
            fosse opcional, quem nunca entra nunca encontra a tranca]

PLANNING -> TASKING                                                  [ativo]
    guard L1/L2: nenhum checkpoint obrigatório pendente
    guard L3+:   nenhum checkpoint obrigatório pendente
                 E planning.clarification_done = true
                 E SE planning.has_contract_change = true:
                   planning.contract_check_done = true E planning.gate1_approved = true
                 E SE alguma porta de mão única está aberta (has_contract_change,
                   has_schema_change, has_new_dependency, writes_third_party — só o
                   booleano false fecha): planning.spec_review_done = true ANTES do Gate 1
                   [regra spec-lens-before-gate1, em qualquer nível]
                 [BLOQUEANTE — não transicionar sem satisfazer. planning.gate1_approved é
                  escrito por UM lugar só, .ai/skills/human-checkpoint.md, quando o
                  checkpoint do Gate 1 é aprovado]
    guard L4+:   tudo de L3+ E
                 todo checkpoint OBRIGATÓRIO em human_checkpoints tem status=approved
                   E decision_quote preenchido E
                 planning.design_doc_done = true E
                 planning.delivery_map_done = true E
                 planning.pr_strategy_done = true E
                 SE planning.is_operational = true: planning.rollback_plan_done = true
                 [BLOQUEANTE e CONJUNTIVO — não há caminho parcial. Fecha o Gate 2:
                  concorrência, scheduler, fila, migração, autorização. Antes desta
                  versão, uma entrega L4 de scheduler SEM mudança de contrato chegava a
                  código com o gate aberto, porque a única perna verificada era a do
                  Gate 1. Regras: l4-planning-artifacts e l4-rollback-when-operational,
                  e o achado é UM POR CAMPO faltante]
    guard L5:    tudo de L4+ E
                 planning.rollback_plan_done = true SEMPRE, independente de
                   planning.is_operational E
                 planning.risk_review_done = true E
                 existe >=1 checkpoint com status=approved E decision_ref E
                   decision_quote preenchidos
                 [BLOQUEANTE — aprovação humana VERIFICÁVEL obrigatória antes de TASKING.
                  Em Level 5 a ausência de aprovação registrada não é lacuna de
                  documentação: é impedimento. Regras: l5-risk-review e
                  l5-approval-anchored]

WAITING_HUMAN_CHECKPOINT -> TASKING | BLOCKED                        [ativo]
    guard TASKING: todos os checkpoints obrigatórios em approved E
                   em L3+, todo checkpoint approved tem decision_quote preenchido E
                   em L3+ com `gh` disponível, todo checkpoint approved tem decision_ref E
                   em L5, todo checkpoint approved tem decision_ref sempre
    guard BLOCKED: algum checkpoint em rejected
                   [rejeição é resultado válido e leva a BLOCKED, nunca a nova tentativa
                    de convencimento]

TASKING -> READY_FOR_IMPLEMENTATION                                  [ativo]
    guard: >=1 task com status em ready ou além E essa task tem linha na tabela
           `## Fatias` (planning.md, ou intake.md no Level 2)
           [a linha completa É a Definition of Ready: arquivos permitidos, fora de
            escopo e verificação preenchidos. Regras: slice-row-exists e as três
            slice-* de forma]

READY_FOR_IMPLEMENTATION -> IMPLEMENTING_TASK                        [ativo]
    guard: task em ready E todas as da coluna `Depende de` da linha dela em done

IMPLEMENTING_TASK -> VERIFYING_TASK                                  [ativo]
    guard: a seção `## Verificação — <TASK>` existe e está preenchida
           (planning.md, ou intake.md no Level 2, sem achado de report-*)

VERIFYING_TASK -> READY_FOR_IMPLEMENTATION | BLOCKED_BY_REGRESSION   [ativo]
    guard READY: a task verificada tem o commit da fatia (`Delivery:`, `Task:` e `Req:`)
                 e foi para done E há próxima task pendente
                 [a task só vai para done DEPOIS do commit: commit é fato, nota é
                  intenção. Quem confronta os dois é slice-commit-evidence, camada 4 de
                  .ai/metrics/verify.sh, em aviso]
    guard BLOCKED_BY_REGRESSION: verificação detectou regressão não resolvida

VERIFYING_TASK -> PREPARING_PR                                       [ativo]
    guard: todas as tasks da entrega em done E verification_baseline capturado
           (command e captured_at preenchidos) E nenhuma entrada de
           regressions_detected sem resolution
           [`zero regressões` lê regressions_detected, que o AGENTE escreve sobre si
            mesmo. O que o ancora é o baseline: type=preexisting só vale para teste
            presente em verification_baseline.failing_tests, e quem cobra isso é a regra
            regression-against-baseline. Sem o baseline capturado antes, "já estava
            falhando" é opinião do avaliado sobre a própria mudança]

PREPARING_PR -> REVIEWING_PR                                         [ativo]
    guard: review-record-<PR-NNN>.md em disco no diretório da entrega E todas as tasks
           declaradas em prs.<PR>.tasks em done

REVIEWING_PR -> WAITING_HUMAN_REVIEW                                 [ativo]
    guard: review-record-<PR-NNN>.md em disco E recomendação registrada (um valor do enum
           ai_review_recommendation) E
           a partir do L2, prs.<PR>.ai_review_mode preenchido E
           quando ai_review_mode = independent, prs.<PR>.independence_evidence preenchido
           [a assimetria é deliberada: independent SEM âncora é ERRO e self_reviewed é
            AVISO. Sem a segunda metade, declarar independência sai mais barato que
            declarar a verdade — e foi assim que o campo passou a medir coragem]

WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED                           [ativo]
    guard: prs.<PR>.status = merged E, sendo human_review_required diferente de false,
           existe checkpoint de Gate 3 em approved — com decision_quote em L3+
           [é o Gate 3 de .ai/agent/human-gates.md ganhando mecanismo: ele reusa o
            registro de checkpoint, porque a decisão de merge é decisão humana como as
            dos Gates 1 e 2. human_review_required é booleano com default true: ausência
            do campo conta como true, e 0, "false" e null NÃO dispensam]

WAITING_HUMAN_REVIEW -> IMPLEMENTING_TASK                            [ativo]
    guard: humano pediu mudanças, registrado: >=1 task em changes_requested
           [pedido de mudança é decisão REGISTRADA no estado, não impressão da conversa]

WAITING_HUMAN_REVIEW -> BLOCKED                                      [ativo]
    guard: humano rejeitou definitivamente: prs.<PR>.status = closed E motivo registrado
           em open_questions

MERGED_OR_ACCEPTED -> READY_FOR_IMPLEMENTATION                       [ativo]
    guard: há task pendente (status em pending | ready)

MERGED_OR_ACCEPTED -> CLOSEOUT                                       [ativo]
    guard: todas as tasks da entrega em done E todos os PRs declarados em merged E
           o bloco follow_ups{} declarado — vazio é declaração válida, ausente não é
           [a conjunção inteira passou a ser verificável nesta versão, porque a segunda
            metade (follow-ups levantados) ganhou o campo que a carrega. `follow_ups: {}`
            é a declaração "levantei e não encontrei nenhum"; a AUSÊNCIA do bloco é a
            ausência do levantamento, e ausência que dispensaria um gate conta como
            presente e obrigatória]

CLOSEOUT -> DONE | BLOCKED_BY_REQUIRED_FOLLOW_UP                     [ativo]
    guard DONE: nenhum follow_up com required_before_closeout=true e status=open E
                artifact_retention.strategy fora de `pending` E
                artifact_retention.audit_record_path preenchido e o arquivo em disco
    guard BLOCKED_BY_REQUIRED_FOLLOW_UP: existe follow_up obrigatório em open
           [required_before_closeout é booleano com default true: follow-up sem o campo
            conta como obrigatório, e 0, "false" e null NÃO dispensam. Status fora do enum
            conta como `open`: trocar a caixa de uma letra não fecha a entrega com dívida
            em pé. Regras: state-closed-followup e retention-order]

BLOCKED_BY_REQUIRED_FOLLOW_UP -> CLOSEOUT                            [ativo]
    guard: todo follow-up obrigatório em `tracked` com backlog_ref preenchido E, com `gh`
           disponível, apontando para issue EXISTENTE
           [a condição de saída é verificável, e é a correção central desta versão.
            `tracked` com backlog_ref vazio ou placeholder é achado de
            followup-tracked-ref; `tracked` com backlog_ref apontando issue inexistente é
            achado de backlog-ref-verifiable, cujo executor é a camada 2b de
            .ai/metrics/verify.sh. SEM `gh` a camada não "passa": ela se declara NÃO
            EXECUTADA e a regra cai para aviso naquela execução. Silêncio é proibido]

BLOCKED_BY_REGRESSION -> VERIFYING_TASK                              [ativo]
    guard: regressão resolvida E re-verificada

DONE -> (terminal)
BLOCKED -> (manual: requer intervenção humana)
```

Qualquer estado pode ir para `BLOCKED`, e a entrada em `BLOCKED` é **sempre** registrada
como transição com motivo. Sair de `BLOCKED` é **manual**: exige intervenção humana, e a
transição de volta nomeia o estado de retorno.

As arestas `WAITING_HUMAN_CHECKPOINT -> BLOCKED` e `WAITING_HUMAN_REVIEW -> BLOCKED` estão
declaradas acima, apesar dessa regra geral, porque as duas têm **guard próprio e
verificável**: checkpoint em `rejected`, e PR em `closed` com motivo registrado. Rejeição
não é bloqueio genérico — é uma decisão humana tomada, registrada e recusada.

## A sala de espera do checkpoint

Entrar em `WAITING_HUMAN_CHECKPOINT` **não é opcional**. Havendo checkpoint obrigatório
pendente, é o único ramo válido a partir de `PLANNING`.

A razão é estrutural, e vale mais que qualquer um dos campos de evidência: **se entrar na
sala de espera fosse opcional, quem nunca entra nunca encontra a tranca.** A checagem de
"todos os obrigatórios aprovados" mora na aresta que **sai** da sala; uma entrega que
pulasse a entrada passaria por fora dela inteira.

Daí as duas travas que se complementam:

- o guard de `PLANNING -> TASKING` exige **nenhum checkpoint obrigatório pendente**;
- a regra `waiting-room-transition` exige que a cadeia de `transitions` **visite**
  `WAITING_HUMAN_CHECKPOINT` **antes** da primeira transição para `TASKING`, sempre que
  houver checkpoint obrigatório declarado.

Quem aprova, o que fica registrado e por que `decision_ref` vale mais que
`decision_quote`: `.ai/agent/human-gates.md` e `.ai/skills/human-checkpoint.md`.

## O estágio de PR, e as duas autoavaliações que ele fecha

O caminho de `VERIFYING_TASK` até `MERGED_OR_ACCEPTED` existia como rótulo nas versões
anteriores: as quatro arestas estavam `[pendente: F6]`, e **nenhum modo ativo as emulava**.
Elas entraram nesta versão, e entraram fechando as duas autoavaliações que eram o caminho
mais curto para o merge.

**A primeira é "autor == revisor".** Uma AI Review feita na mesma sessão que implementou
herda todas as premissas do autor, inclusive as erradas — ela não revisa, relê. O guard de
`REVIEWING_PR -> WAITING_HUMAN_REVIEW` exige o **modo declarado** a partir do L2, e exige a
**âncora** quando o modo é `independent`. A assimetria das consequências é o mecanismo:

- `independent` **sem** `independence_evidence` → **erro**;
- `self_reviewed` → **aviso**, sempre, e nenhuma flag o promove.

Sem a segunda metade, declarar independência sai mais barato que declarar a verdade.

**A segunda é "já estava falhando".** Relabelar uma regressão como pré-existente passava em
todos os gates e levava direto a `PREPARING_PR`. O guard de `VERIFYING_TASK ->
PREPARING_PR` lê `regressions_detected`, que o agente escreve sobre si mesmo — e o que o
ancora é `verification_baseline`, capturado na árvore limpa **antes da primeira task**.
`type: preexisting` só vale para teste presente naquela lista.

A correção dos dois é a mesma, e é a regra geral deste framework: **comparar com algo que
existia antes** (baseline) ou **com algo que mora fora** (âncora).

## O estágio de fechamento, e a dívida decorativa que ele fecha

O caminho de `MERGED_OR_ACCEPTED` até `DONE` existia como rótulo nas versões anteriores: as
quatro arestas estavam `[pendente: F8]`, e **nenhum modo ativo as emulava**. Elas entraram
nesta versão, e entraram fechando a saída mais barata que restava.

**A saída era a dívida decorativa.** Um follow-up com `backlog_ref: "#42"` apontando para
issue inexistente é **pior que nenhum follow-up**: ele consome a sensação de ter tratado o
risco e não trata nada. O caminho mais curto para `DONE` sempre foi anotar a dívida e
seguir, e a anotação satisfazia qualquer verificação que só olhasse se o campo estava
preenchido.

A correção tem duas camadas, e as duas são necessárias:

- **offline** — `followup-tracked-ref` cobra `backlog_ref` **preenchido e não placeholder**
  em todo follow-up `tracked`. É o que se pode verificar sem rede.
- **âncora externa** — `backlog-ref-verifiable` cobra a **issue existente**, pela camada 2b
  de `.ai/metrics/verify.sh`. É a única das duas que distingue dívida rastreada de dívida
  escrita.

**E sem `gh` a segunda camada NÃO passa calada.** Ela se declara **não executada**, nomeia
o que deixou de verificar, e a regra cai para **aviso** naquela execução. Na linhagem de
origem a regra correspondente é `severity: erro` com `executado_por` nomeando um script
cuja camada é **código morto** — faz `grep` em sintaxe YAML sobre um arquivo JSON, nunca
casa, nunca acusa. É a mesma doença que este framework existe para não ter, sobrevivendo
dentro do próprio verificador.

**A ordem da retenção também é guard, não convenção.** Nada é removido antes de o
permanente estar consolidado e o registro de auditoria **gravado**: `retention-order` acusa
`artifact_retention.transient_artifacts_removed: true` com `audit_record_path` vazio ou
apontando arquivo que não existe em disco. A razão é que a remoção é irreversível e o
registro é a única coisa que sobrevive a ela.

## O preço do Level 4 e 5, e por que ele é conjuntivo

As duas arestas de saída de `PLANNING` ganharam nesta versão os guards de **L4+** e **L5**,
e os dois são **bloqueantes e conjuntivos**: L4 exige os três artefatos de planejamento
(design, mapa, estratégia de PR) mais o rollback quando a entrega é
operacional; L5 exige tudo isso mais a revisão de risco mais **aprovação humana ancorada**.
Não há caminho parcial, e isso é deliberado.

**A tentação aqui é a oposta da do Level 1.** No trivial, o risco é cerimônia; no crítico, o
risco é **desconto**. Toda vez que um artefato de L4/L5 é pulado "porque dá no mesmo", o
nível virou Level 3 com nome maior — e o que o Level 4 tem a mais do que o 3 é exatamente a
classe de defeito que não aparece no teste do caminho feliz.

**O que estava aberto antes desta versão, e fechou:** uma entrega Level 4 de **scheduler sem
mudança de contrato** chegava a código com o Gate 2 aberto. A única perna verificada na saída
de `PLANNING` era a do Gate 1 (`planning.has_contract_change`), e scheduler novo não toca
contrato nenhum. O guard L4+ exige **todo checkpoint obrigatório aprovado com citação**, o
que dá mecanismo ao Gate 2 de `.ai/agent/human-gates.md`.

**E a ordem também é guard, não convenção.** Com porta de mão única aberta — contrato,
schema, dependência nova ou escrita em terceiro —, a lente adversarial de spec roda **antes**
do Gate 1, em qualquer nível: `spec-lens-before-gate1` acusa a entrega cujo Gate 1 está
aprovado com `planning.spec_review_done` ainda pendente. O motivo é de custo, e é o único argumento de
que esta fase precisa — **requisito ruim que passa custa a entrega inteira; código ruim que
passa custa um PR.**

**A escalada por operação é a única perna com escape, e o escape é auditável.** Uma entrega
que declara `planning.is_operational: true` e **permanece** Level 3 é achado
(`escalation-operational`), salvo se houver premissa registrada em `assumptions` nomeando a
permanência. O escape existe para não impedir a exceção legítima — filtro simples sobre
comportamento já coberto e testado — e mora em `assumptions` justamente para ficar visível a
quem revisa. Ver `.ai/agent/level-policy.md`, seção "Escalada por operação".

## Regra de transição

O agente **sempre** valida a pré-condição antes de transicionar.

**Não transicionar = não escrever o novo estado.** Se a pré-condição falhar:

1. **mantenha o estado atual** — não escreva `status`;
2. **registre o motivo** em `open_questions` (ou em `risks`, quando o campo existir);
3. **reporte o que está bloqueando**, nomeando a pré-condição que não foi satisfeita;
4. **não tente contornar.**

Contornar inclui: escrever o estado seguinte "porque o resto já está pronto", relaxar a
pré-condição no próprio artefato, declarar a pré-condição satisfeita sem a evidência que
ela pede, e trocar o valor de um campo de isenção para que a trava deixe de morder. Os
quatro são o mesmo movimento: o avaliado editando o critério de avaliação.

## Estados `BLOCKED_BY_*`

Existem três estados de bloqueio, e são três porque a **saída** de cada um é diferente.
Um estado `BLOCKED` genérico apaga essa diferença e produz entrega parada sem ninguém
saber o que a destrava.

| Estado | Por que existe | Entra quando | Sai quando |
|---|---|---|---|
| `BLOCKED` | bloqueio que o framework não modela: decisão de produto, dependência externa, indisponibilidade de quem aprova | qualquer ponto da cadeia, por decisão registrada | **manual**: humano destrava e a transição de volta nomeia o estado de retorno |
| `BLOCKED_BY_REQUIRED_FOLLOW_UP` | follow-up classificado como obrigatório não pode ser "anotado para depois": entrega que fecha com dívida obrigatória aberta fecha mentindo | no closeout, com follow-up obrigatório em `open` | todo follow-up obrigatório vira `tracked` com `backlog_ref` apontando **issue existente**; volta para `CLOSEOUT` |
| `BLOCKED_BY_REGRESSION` | regressão detectada na verificação não é "achado incidental": é a mudança corrente quebrando o que funcionava | na verificação, com falha ausente do baseline capturado antes | a regressão é resolvida **e re-verificada**; volta para `VERIFYING_TASK` |

`BLOCKED_BY_REGRESSION` tem uma razão específica de existir separado: sem ele, a saída mais
curta para o agente é **relabelar a regressão como pré-existente** e seguir. O estado
próprio torna a regressão um fato do estado da entrega, não uma frase no relatório.

## Visibilidade de bloqueio

Entrar em qualquer `BLOCKED*` **sem tornar o bloqueio visível fora do repositório** é o
mesmo que não tratar o bloqueio: a entrega para, o estado diz que parou, e ninguém que
pode destravar olha para o estado.

Ao entrar em qualquer `BLOCKED*`:

- **com `gh` disponível** — abra ou comente uma issue com o **motivo** e a **entrega**
  (id e caminho do estado). A issue é a âncora externa: ela existe fora do arquivo que o
  agente escreve sobre si mesmo.
- **sem `gh`** — escreva um **AVISO explícito** no estado (em `open_questions`) dizendo
  que o bloqueio **não** foi publicado, e reporte isso na mensagem ao humano.

A segunda forma é inferior e está declarada como inferior. Não a apresente como
equivalente.

## Escrita multi-dev

Em entregas com **sub-branches por task**, o estado é escrito **somente na branch da
entrega**, nos **pontos de integração**.

**Sub-branch de task não escreve o estado.** O motivo é operacional: o estado é um arquivo
único que toda task tocaria, e duas tasks em paralelo produzem conflito de merge no
artefato de **governança** — o lugar onde conflito é mais caro e menos informativo. O
conteúdo da task vive na linha de fatia e na seção de verificação; o estado consolida na
integração.

Consequência prática da regra 2 de escrita (concorrência otimista): ao integrar, **re-leia**
o estado antes de gravar. `updated_at` diferente do que você leu significa que outro agente
gravou nesse intervalo, e a sua escrita seria uma sobrescrita cega.

### O claim mora fora do repositório: `tasks.*.task_issue`

Em Level 4 e 5 com mais de um responsável, cada task carrega `task_issue` — a issue que a
representa —, e **o claim é o assignee dessa issue**, nunca um nome escrito em arquivo.

A razão é mecânica, não de estilo: nome em arquivo é claim que **duas sessões escrevem ao
mesmo tempo sem conflito de merge visível**. Cada uma grava o seu nome na sua branch, as
duas mergeiam, e o arquivo final tem um nome só — o da última. O assignee da issue é estado
que mora **fora** do repositório e tem um dono só por construção.

**Limite declarado:** "mais de um responsável" **não é legível no estado**. Não existe
campo que diga quantas pessoas trabalham na entrega, e inventar um seria campo sem regra
que o leia. O que `task-issue-multidev` cobra é o **esquema pela metade**: uma task com
`task_issue` preenchido declara o claim por issue, e aí a task sem o campo é task cujo
claim não mora em lugar nenhum.

## Retomada: o estado mais o `git log`

Retomar uma entrega é ler **duas** fontes: o `delivery-state.json`, que guarda o que o git
não sabe (nível, gates, aprovações, follow-ups e o `status` de cada task), e o `git log`,
que guarda o que foi feito — um commit por fatia, com `Delivery:`, `Task:` e `Req:` em linha
própria da mensagem.

**Quando as duas discordam, vale o commit.** Commit é fato, nota é intenção:

| O estado diz | O git diz | O que fazer |
|---|---|---|
| task em `done` ou `reviewing` | nenhum commit a nomeia | a implementação não está provada: reporte, e não trate a task como feita |
| task em `pending`, `ready` ou `blocked` | um commit a nomeia | o estado está atrasado: corrija o estado a partir do commit, nunca o contrário |
| `Req:` do commit fora da coluna `REQ` da linha | — | o commit fechou requisito que a fatia não declarou: pare e pergunte |

## Regras de escrita do estado

Idênticas às de `.ai/templates/delivery-state.md`, de propósito: quem escreve o estado lê
um dos dois arquivos, nunca os dois.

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

## Nenhum exemplo com valor divergente do vigente

Este arquivo **não** exemplifica `schema_version`. A versão vigente tem **um** lugar
declarado — `.ai/agent/registry.md` — e é confrontada por check automático com a constante
do verificador e com o esqueleto do template.

A razão é um defeito medido: na origem este mesmo arquivo exemplificava uma versão de
schema e falava em "aceita qualquer 3.x", enquanto o registry declarava piso `4.0` — **três
valores para um campo, em dois arquivos da fundação**, e nenhum check confrontando-os. Um
exemplo com valor divergente do vigente não é ilustração: é uma segunda fonte de verdade,
e é sempre a cópia no exemplo que fica velha.
