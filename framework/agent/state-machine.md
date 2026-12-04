# State machine — estados da entrega, transições e guards

> **Nível de mudança: `fundacional`.** Este arquivo é proprietário do vocabulário de
> estados citado pelo `.ai/agent/registry.md`. Alterar o conjunto de estados ou uma
> pré-condição existente exige decision-log e bump **MAIOR**; acrescentar transição nova
> sem alterar as existentes é `fundacional-aditivo`.

A entrega tem memória entre sessões, e a memória é **um** arquivo:
`.ai/deliveries/<delivery-id>/delivery-state.json`. O esqueleto canônico e as regras de
escrita estão em `.ai/templates/delivery-state.md`.

Este arquivo responde a duas perguntas, e só a essas duas: **quais são os estados** e
**o que tem de ser verdade antes de sair de um deles**.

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
           E spec de planejamento concluída (artifacts.spec = done E spec.md em disco)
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
                 [BLOQUEANTE — não transicionar sem satisfazer. planning.gate1_approved é
                  escrito por UM lugar só, .ai/skills/human-checkpoint.md, quando o
                  checkpoint do Gate 1 é aprovado]

WAITING_HUMAN_CHECKPOINT -> TASKING | BLOCKED                        [ativo]
    guard TASKING: todos os checkpoints obrigatórios em approved E
                   em L3+, todo checkpoint approved tem decision_quote preenchido E
                   em L3+ com `gh` disponível, todo checkpoint approved tem decision_ref E
                   em L5, todo checkpoint approved tem decision_ref sempre
    guard BLOCKED: algum checkpoint em rejected
                   [rejeição é resultado válido e leva a BLOCKED, nunca a nova tentativa
                    de convencimento]

TASKING -> READY_FOR_IMPLEMENTATION                                  [ativo]
    guard: >=1 task com definition_of_ready=done E o task card dessa task existe em
           disco (task-card-<TASK-NNN>.md no diretório da entrega)
           [o cruzamento do checklist do card com o campo do estado é de fase posterior;
            a EXISTÊNCIA do arquivo é verificável agora]

READY_FOR_IMPLEMENTATION -> IMPLEMENTING_TASK                        [ativo]
    guard: task tem DoR=done E todas as de blocked_by em done

IMPLEMENTING_TASK -> VERIFYING_TASK                                  [ativo]
    guard: implementation-report existe e preenchido
           (implementation-report-<TASK>.md no diretório da entrega, sem achado de lint)

VERIFYING_TASK -> READY_FOR_IMPLEMENTATION | BLOCKED_BY_REGRESSION   [ativo]
    guard READY: há próxima task pendente
    guard BLOCKED_BY_REGRESSION: verificação detectou regressão não resolvida

VERIFYING_TASK -> PREPARING_PR                                       [pendente: F6]
    guard: todas as tasks da entrega em done E baseline estruturado comparado — o
           campo prs{} e verification_baseline{} nascem na F6

PREPARING_PR -> REVIEWING_PR                                         [pendente: F6]
    guard: descrição de PR produzida a partir do template — a F6 cria o template

REVIEWING_PR -> WAITING_HUMAN_REVIEW                                 [pendente: F6]
    guard: AI Review concluída com evidência de independência — o campo
           independence_evidence nasce na F6

WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED                           [pendente: F6]
    guard: Human Review decidiu o merge, com âncora externa verificável

MERGED_OR_ACCEPTED -> CLOSEOUT                                       [pendente: F8]
    guard: entrega integrada E follow-ups levantados — o campo follow_ups{} nasce na F8

CLOSEOUT -> DONE                                                     [pendente: F8]
    guard: nenhum follow-up obrigatório aberto E retenção de artefato decidida

CLOSEOUT -> BLOCKED_BY_REQUIRED_FOLLOW_UP                            [pendente: F8]
    guard: existe follow-up classificado como obrigatório e não resolvido

BLOCKED_BY_REQUIRED_FOLLOW_UP -> CLOSEOUT                            [pendente: F8]
    guard: follow-up obrigatório resolvido e verificado

BLOCKED_BY_REGRESSION -> VERIFYING_TASK                              [ativo]
    guard: regressão resolvida E re-verificada

DONE -> (terminal)
BLOCKED -> (manual: requer intervenção humana)
```

Qualquer estado pode ir para `BLOCKED`, e a entrada em `BLOCKED` é **sempre** registrada
como transição com motivo. Sair de `BLOCKED` é **manual**: exige intervenção humana, e a
transição de volta nomeia o estado de retorno.

A aresta `WAITING_HUMAN_CHECKPOINT -> BLOCKED` está declarada acima, apesar dessa regra
geral, porque ela tem **guard próprio e verificável**: checkpoint em `rejected`. Rejeição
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
| `BLOCKED_BY_REQUIRED_FOLLOW_UP` | follow-up classificado como obrigatório não pode ser "anotado para depois": entrega que fecha com dívida obrigatória aberta fecha mentindo | no closeout, com follow-up obrigatório aberto | o follow-up é resolvido **e verificado**; volta para `CLOSEOUT` |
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
conteúdo da task vive no card e no relatório da task; o estado consolida na integração.

Consequência prática da regra 2 de escrita (concorrência otimista): ao integrar, **re-leia**
o estado antes de gravar. `updated_at` diferente do que você leu significa que outro agente
gravou nesse intervalo, e a sua escrita seria uma sobrescrita cega.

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

## Nenhum exemplo com valor divergente do vigente

Este arquivo **não** exemplifica `schema_version`. A versão vigente tem **um** lugar
declarado — `.ai/agent/registry.md` — e é confrontada por check automático com a constante
do verificador e com o esqueleto do template.

A razão é um defeito medido: na origem este mesmo arquivo exemplificava uma versão de
schema e falava em "aceita qualquer 3.x", enquanto o registry declarava piso `4.0` — **três
valores para um campo, em dois arquivos da fundação**, e nenhum check confrontando-os. Um
exemplo com valor divergente do vigente não é ilustração: é uma segunda fonte de verdade,
e é sempre a cópia no exemplo que fica velha.
