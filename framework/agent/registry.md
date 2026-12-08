# Registry — vocabulário fechado do AI SLDC Framework

> **Nível de mudança: `fundacional`.** Alterar este arquivo é quebra de contrato na
> fundação: exige decision-log em `docs/decisions/` e bump **MAIOR**. Adição que não
> altera nem remove contrato existente é `fundacional-aditivo` e permite bump **MENOR**.
> Ver `EVOLUTION.md` no repositório do framework.

Este arquivo é a **fonte única** de enums e esquemas de ID. Nenhum outro artefato declara
enum próprio: ou usa um valor listado aqui, ou aponta o arquivo proprietário do conceito
na tabela de delegação.

Identificadores são sempre **inglês, ASCII, sem acento**. A prosa é PT-BR.

**A `v2.0.0` não mudou nenhum enum e nenhum esquema de ID deste arquivo.** Ela consolidou os
artefatos de entrega — 19 do diretório ativo de uma entrega Level 5 em 9 —, e o que mudou
aqui é só **em qual arquivo** uma seção mora. Em particular, `schema_version` continua
`1.0`: as chaves de `artifacts{}` e os booleanos de `planning{}` são **semânticos**, nunca
foram nomes de arquivo, e passaram a marcar seção em vez de arquivo. Ver
`docs/decisions/DEC-010-consolidacao-de-artefatos-de-entrega.md`.

## Esquemas de ID

| Prefixo | Uso | Formato | Escopo de unicidade |
|---|---|---|---|
| `FEATURE-` | entrega | `FEATURE-NNN` | repositório |
| `REQ-` | requisito funcional | `REQ-NNN` (`001`–`099`) | entrega, **nunca reutilizado** |
| `REQ-` | requisito não funcional | `REQ-1NN` (`100`+) | entrega, **nunca reutilizado** |
| `TASK-` | task de implementação | `TASK-NNN` | entrega |
| `PR-` | pull request da entrega | `PR-NNN` | entrega |
| `CHK-` | checkpoint humano | `CHK-NNN` | entrega |
| `DEC-` | decisão registrada | `DEC-NNN` | repositório |
| `FU-` | follow-up | `FU-NNN` | entrega |
| `RISK-` | risco identificado | `RISK-NNN` | entrega |

`NNN` é decimal de três dígitos com zeros à esquerda (`001`, `042`, `100`). Acima de
`999` o campo cresce para a quantidade de dígitos necessária, sem mudar o prefixo.

**`DEC-` e `REQ-` nunca são reutilizados.** Decisão revogada mantém o número e muda de
status; requisito removido mantém o número e some do escopo. Reciclar número apaga
rastro: um `REQ-007` que significou duas coisas em momentos diferentes torna qualquer
auditoria de cobertura inconclusiva.

A regra vale **inclusive contra o próprio roteiro do framework**, e já foi exercida
**quatro vezes**: o roteiro da `v0.6.0` pedia a decisão de aprovação verificável como
`DEC-004`, número ocupado desde a `v0.5.0`, e ela nasceu como `DEC-005`; o roteiro da
`v0.7.0` pediu a decisão de autor-não-é-revisor como `DEC-005`, número que a própria
`v0.6.0` acabara de ocupar, e ela nasceu como `DEC-006`; o roteiro da `v0.8.0` pediu a
decisão do preço do nível crítico como `DEC-006`, ocupado pela `v0.7.0`, e ela nasceu como
`DEC-007`; o roteiro da `v0.9.0` pediu a decisão de que métrica mede entrega como
`DEC-007`, ocupado pela `v0.8.0`, e ela nasceu como `DEC-008`. Nos quatro casos a nota de
numeração está no próprio arquivo. Número pedido por quem não sabia que ele estava ocupado continua ocupado —
e o formato do decision-log (`.ai/templates/decision-log.md`) diz o que fazer quando uma
decisão substitui outra: muda de status e **aponta a substituta**, nunca é apagada.

Os demais prefixos também não são reutilizados dentro do escopo de unicidade da própria
entrega.

A unicidade de `REQ-` dentro da entrega deixou de ser só regra escrita: ela é **verificada**
por `spec-req-ids` sobre `.ai/deliveries/<delivery-id>/planning.md`, e o fechamento
requisito ↔ task por `spec-traceability`. Esquema de ID sem executor é esquema que o
primeiro artefato apressado contradiz.

**`FU-` passou a ter uso real nesta versão.** Ele é a chave de `follow_ups{}` no estado da
entrega e a coluna `FU` do closeout, e tem **quatro** regras que o leem. A **forma** do id é
verificada por `id-format`, como todos os outros prefixos; o que torna o follow-up diferente
de `RISK-` é que o conteúdo dele também é verificado — `backlog_ref` tem de apontar para
issue **existente** quando o follow-up é obrigatório.

**`DEC-` passou a ter uso real no estado nesta versão**, pela lista `decisions[]`. A forma do
id é verificada por `id-format`; a correspondência entre o id e um arquivo em
`docs/decisions/` do repositório **filho** não é — e o limite está declarado em
`.ai/templates/delivery-state.md`, seção `decisions[]`. No repositório do **framework** essa
correspondência é verificada, pelo check 7 de `validate-source.sh`.

**`RISK-` passou a ter uso real na `v0.8.0`**, e o uso é declarativo: ele nomeia o risco na
seção `Riscos da entrega` de `.ai/templates/planning.md` e na lista `risks[]` do estado. Até
a `v1.1.0` ele era escrito em DUAS tabelas — `Riscos de projeto` do design doc e
`Riscos da entrega` do mapa —, e o mesmo `RISK-NNN` podia aparecer nas duas com mitigações
diferentes sem nada acusar; a `v2.0.0` as fundiu numa só, com coluna de fase. A **forma** do id é
verificada por `id-format`, como todos os outros prefixos; o que **não** existe é regra que
cobre a correspondência entre o `RISK-NNN` citado num artefato e a entrada de `risks[]` —
`risks[]` é campo sem leitor nesta versão, e isso está declarado em
`.ai/templates/delivery-state.md`. Esquema de ID com forma verificada e semântica não
verificada é melhor que o inverso, e o limite está dito em vez de fingido.

## `schema_version`

**Versão vigente: `"1.0"`.**

**Não existe conjunto de versões aceitas.** O eixo da tolerância não é uma lista de
versões; é o **estado da entrega**:

- **entrega aberta** — exige a `schema_version` vigente. Estado aberto em versão
  diferente da vigente é achado de erro, não aviso.
- **entrega fechada ou congelada** — mantém a MINOR em que foi fechada e fica **isenta**
  das regras de contrato novo. Entrega concluída não é reaberta para satisfazer uma
  regra que não existia quando ela foi fechada.

Três lugares podem dizer a versão vigente, e os **três** são confrontados por **check
automático** no repositório central (check 1 de `validate-source.sh`):

1. a constante `SCHEMA_VERSION` do verificador (`.ai/lint/check-artifacts.py`);
2. o `schema_version` do **esqueleto JSON** do template do estado
   (`.ai/templates/delivery-state.md`);
3. a linha **Versão vigente** deste arquivo.

Qualquer divergência entre eles reprova o gate. Lugares declarando a versão e nenhum check
confrontando-os é como uma versão vigente se torna duas — e na origem virou três, com um
arquivo da fundação exemplificando `3.1` e falando em "aceita qualquer 3.x" enquanto este
registry declarava piso `4.0`.

### Nota de piso

`1.0` é o **piso** do framework. Não existe estado em formato anterior a `1.0` e não há
script de migração para versões inexistentes. Qualquer `schema_version` menor que `1.0`
é achado de erro, nunca candidato a migração.

## Enums de propriedade deste registry

### `context_pattern_status`

Status de um padrão documentado em `.ai/context/`.

| Valor | Significado |
|---|---|
| `established` | padrão vigente; pode ser replicado em código novo |
| `acknowledged_debt` | padrão existente com débito reconhecido; **nunca** replicado em código novo |

**Regra de ausência.** Padrão sem o campo `status` equivale a `established`. A ausência
não gera achado — gera o valor padrão, que é o permissivo, porque a maioria dos padrões
documentados é vigente.

**Regra de débito.** `acknowledged_debt` exige **uma** das duas formas, e a exigência é
fail-closed — débito sem nenhuma das duas é achado de erro:

1. campo `alternativa:` apontando **caminho de arquivo existente** com o padrão a seguir
   no lugar; ou
2. a declaração **literal** `alternativa: sem alternativa definida — checkpoint obrigatório`,
   que obriga abrir checkpoint humano **antes** de implementar algo naquele território.

Débito reconhecido com `alternativa:` para arquivo inexistente é achado de erro: aponta
para lugar nenhum e, na prática, libera a replicação do padrão que foi marcado como
débito.

### `delivery_final_status`

Estado de **fechamento** da entrega, no campo `final_status` do
`.ai/deliveries/<delivery-id>/delivery-state.json`.

| Valor | Significado |
|---|---|
| `null` | entrega **aberta**. É o valor do esqueleto do template |
| `closed` | entrega **encerrada**, sem dívida obrigatória pendente |
| `closed_with_required_follow_up_tracked` | entrega **encerrada** com dívida obrigatória **rastreada**: o follow-up está em `tracked`, com `backlog_ref` apontando issue existente |
| `blocked_by_required_follow_up` | entrega **parada** no closeout: existe follow-up obrigatório que ainda não ganhou âncora externa. **Não** é fechamento |
| `frozen` | entrega **congelada**: encerrada sem conclusão, guardada por auditoria |

A família `closed*` tem **dois** membros nesta versão: `closed` e
`closed_with_required_follow_up_tracked`. A verificação da família é feita **por prefixo**,
e foi por isso que o segundo membro entrou sem que nenhuma regra fosse reescrita.

**`blocked_by_required_follow_up` não pertence à família.** Ele é o valor da entrega que
**não fechou**: a dívida obrigatória existe e ainda não tem âncora. Ele concede a isenção de
classe `progressao` como qualquer outro valor do enum — entrega parada não avança, e era
disso que os gates de progressão tratavam —, e **não** concede nenhuma isenção de
integridade.

**Fechar com dívida obrigatória aberta é achado.** `closed*` com follow-up
`required_before_closeout: true` e `status: open` é acusado por `state-closed-followup`,
que é de classe `integridade` e portanto **não** é silenciada pelo próprio campo que a
entrega acabou de escrever.

**Regra de ausência.** A chave `final_status` é **obrigatória**. Chave ausente conta como
**presente e obrigatória**: campo ausente que dispensaria um gate nunca dispensa.

**Regra de valor desconhecido.** Valor fora deste enum é achado de erro **e não concede
isenção nenhuma**. Só os valores do enum concedem. Na origem bastava escrever qualquer
coisa no campo para a entrega se declarar fora do alcance das travas.

**Regra de coerência.** `final_status` no enum exige `status` **terminal**: `DONE`,
`CLOSEOUT`, `MERGED_OR_ACCEPTED` ou `BLOCKED*`. Entrega que declara fechamento com
`status: IMPLEMENTING_TASK` declara fechamento e avanço ao mesmo tempo.

### `ai_review_mode`

Modo em que a AI Review de um PR foi executada, no campo `prs.*.ai_review_mode` do
`.ai/deliveries/<delivery-id>/delivery-state.json`.

| Valor | Significado |
|---|---|
| `independent` | a revisão correu em **sessão ou sub-agente novo**, sem receber o `implementation-report` do autor antes de formar julgamento próprio. Exige **âncora**: id de sub-agente, link de run, ou timestamp de sessão distinta |
| `self_reviewed` | modo **degradado**: a revisão correu na **mesma sessão que implementou**. É permitido quando não há mecanismo de sub-agente, e é **sempre declarado** — nunca silencioso |

**Declarar o modo é obrigatório em Level 4 e 5.** `null` no campo, numa entrega Level 4/5
em fase de PR, é achado de `ai-review-mode-required` — ausência não é "não houve revisão";
é revisão sem dizer quem a fez.

**A assimetria das duas consequências é deliberada**, e é a correção central desta versão:

| Situação | Consequência |
|---|---|
| `independent` **sem** `independence_evidence` | **erro** |
| `self_reviewed` | **aviso**, sempre, em toda ocorrência, inclusive L1/L2 — e **não** promovido por `--severity erro` |

Na linhagem de origem era o contrário na prática: `self_reviewed` emitia aviso e
`independent` não emitia nada. **O modo honesto custava mais que o modo falso**, e o campo
passou a medir coragem em vez de independência. Ver
`docs/decisions/DEC-006-autor-nao-e-revisor.md` no repositório do framework.

**Regra de valor desconhecido.** Valor fora deste enum é achado **e conta como
`independent`** para a regra de evidência: trocar a caixa de uma letra (`"Independent"`)
não desliga a exigência de âncora.

### `ai_review_recommendation`

Recomendação registrada na seção "Recomendação" do `review-record-<PR-NNN>.md`.

| Valor | Significado |
|---|---|
| `ok_for_human_review` | a triagem não encontrou bloqueante; o PR pode seguir para a decisão humana |
| `request_changes` | há achado que deve ser tratado antes de o humano gastar atenção |
| `needs_human_judgment` | a triagem encontrou algo que ela **não** pode decidir — risco de produto, arquitetura ou segurança |

**É UM único valor.** Dois valores na linha é achado de `enum-ai-review`: na origem a
regra só verificava pertinência, e `approve / request_changes` passava — quem lê não sabe
qual dos dois vale.

**AI Review é triagem, e nenhum destes valores aprova merge.** `ok_for_human_review` diz
que a triagem terminou, não que a mudança é aceitável.

### `pr_review_decision`

Decisão registrada na seção "Decisão" do `review-record-<PR-NNN>.md`.

| Valor | Significado |
|---|---|
| `approve` | o diff corresponde ao que a task pediu, sem ressalva |
| `approve_with_notes` | corresponde, e há observação que **não** bloqueia |
| `approve_with_required_follow_up` | corresponde, e há follow-up **obrigatório** — a dívida é registrada, não esquecida |
| `request_changes` | o diff **não** corresponde ao combinado; há mudança a fazer antes de seguir |
| `needs_human_judgment` | a análise encontrou algo que ela não decide |

**É UM único valor**, pela mesma razão, e com a mesma regra (`enum-pr-review`).

**Nenhum destes valores é o merge.** PR Review é **análise do diff contra o combinado**; o
merge é o Gate 3, decidido por humano (`.ai/agent/human-gates.md`).

### Tolerância de schema por estado da entrega

O eixo da tolerância é o **estado da entrega**, nunca a idade do schema:

| Estado da entrega | `schema_version` exigida | Regras de contrato novo |
|---|---|---|
| aberta (`final_status` nulo, ausente ou fora do enum) | a **vigente** | aplicam-se integralmente |
| `closed` ou `frozen` | a MINOR em que foi fechada | **isenta** |

**Não existe conjunto de versões aceitas.** Um conjunto cresce a cada bump e torna a
tolerância permanente por acumulação. Ver
`docs/decisions/DEC-003-estado-json-e-tolerancia.md` no repositório do framework.

### Classes de isenção de regra

Toda regra que avalia conteúdo dentro de um diretório de entrega pertence a **uma** de duas
classes de isenção, e só a essas duas:

| Classe | Silencia em entrega `closed`/`frozen`? | Exemplos |
|---|---|---|
| `progressao` | **sim** — a regra existe para impedir que a entrega *avance* sem gate, e entrega parada não avança | gate pendente, sala de espera, DoR |
| `integridade` | **nunca** | enum inválido, forma incompreensível, citação fabricada, coerência de `final_status` |

**Regra de ausência.** Regra sem classe de isenção declarada é `integridade`. É o default
fail-closed: regra que esquece de se declarar **não** ganha isenção de graça.

**Ordem de validação, não negociável.** `status` e `level` são validados **ANTES** de
qualquer avaliação de isenção. Na origem, com `final_status: frozen`, um `status: "LIXO"` e
um `level: 99` passavam — o campo que concede isenção era lido antes dos campos que dizem
se o arquivo faz sentido. E trocar aquele único campo silenciava **seis** travas de uma
vez, com o `status` ainda em `IMPLEMENTING_TASK`.

Nesta versão as regras de classe `progressao` são **treze**: `planning-contract-gate`,
`task-requirements-link`, `task-card-exists`, `checkpoint-required-approved`,
`waiting-room-transition`, `ai-review-mode-required`, `dor-checklist-coherent`,
`baseline-before-first-task`, `l4-planning-artifacts`, `l4-rollback-when-operational`,
`l5-risk-review`, `l5-approval-anchored` e `spec-lens-before-gate1`. Todas existem para
impedir que a entrega **avance** sem gate — e entrega parada não avança. As regras de spec e de contract-check **não** são de progressão:
spec com `REQ` duplicado continua errada numa entrega congelada, e por isso ficam no default
`integridade`.

A família do checkpoint se divide pela **mesma** linha, e a divisão é o par que a prova:
**congelar uma entrega com gate aberto é legítimo** (a entrega parou de avançar, e era disso
que o gate tratava), enquanto **congelar uma entrega com citação fabricada não é** — a
fabricação não deixa de ser fabricação porque a entrega fechou. Por isso
`checkpoint-quote-paraphrase`, `checkpoint-decision-quote`, `checkpoint-decision-ref`,
`checkpoint-status-enum` e `gate1-written-by-checkpoint` são `integridade`.

A família do **PR** se divide pela mesma linha, e o par que a prova é o mesmo movimento:
**congelar uma entrega sem o AI Review é legítimo** (a entrega parou de avançar), enquanto
**congelar uma entrega que declara `independent` sem âncora não é** — a independência
declarada e não havida não deixa de ser declaração falsa porque a entrega fechou. Por isso
`ai-review-mode-required`, `dor-checklist-coherent` e `baseline-before-first-task` são
`progressao`, e `pr-status-enum`, `state-pr-reference`,
`ai-review-independence-evidence`, `ai-review-self-reviewed-warning` e
`regression-against-baseline` são `integridade`.

A família do **Level 4/5** se divide pela mesma linha, e o par que a prova é o mesmo
movimento: **congelar uma entrega com o planejamento Level 4 incompleto é legítimo** (a
entrega parou de avançar, e era disso que o gate tratava), enquanto **congelar uma entrega
que declara `rollback_validated: true` sem o plano em disco que o comprove não é** — rollback
não exercitado é intenção, e a fabricação não deixa de ser fabricação porque a entrega
fechou. Por isso `l4-planning-artifacts`, `l4-rollback-when-operational`, `l5-risk-review`,
`l5-approval-anchored` e `spec-lens-before-gate1` são `progressao`, e
`rollback-validated-evidence`, `breaking-consumers-evidence`, `risk-review-verdict`,
`escalation-operational`, `delivery-map-parallel-disjoint`, `cross-delivery-conflict` e
`task-issue-multidev` são `integridade`.

A família do **closeout** é a primeira que **não** se divide: as **dez** regras desta versão
são `integridade`, todas. O motivo é que nenhuma delas existe para impedir avanço — a
entrega já parou. Elas existem para impedir que o **rastro do fechamento** seja fabricado:
dívida obrigatória declarada fechada, âncora apontando para issue inexistente, artefato
removido antes de o registro existir, número de métrica sem fonte, arquivo morto reescrito
depois de fechado. Conceder isenção a qualquer uma delas seria conceder isenção **pelo
próprio campo que a entrega escreve ao fechar** — a entrega se isentando das regras que
avaliam o seu fechamento.

A suíte prova a divisão **nas duas direções**: achado de **progressão** silencia em
`final_status: frozen`, e achado de **integridade** sobrevive ao mesmo campo.

**Divisão TIPO × GATE nos booleanos de `planning{}`.** O **tipo** dos quatro campos é
verificado por `state-form-comprehensible`, que é `integridade` e nunca silencia; o **gate**
por `planning-contract-gate`, que é `progressao` e silencia em entrega parada. Sem essa
divisão, um `gate1_approved: "true"` numa entrega `frozen` não seria acusado por ninguém —
o gate silenciaria e o tipo não teria dono.

## Enums com proprietário delegado

Conceitos cujo vocabulário pertence a outro arquivo. Este registry **não** redeclara os
valores: aponta o dono. Linha marcada `— criado na F<N>` descreve um arquivo que **ainda
não existe** nesta versão do framework; a atribuição de fase é previsão do roteiro, não
contrato.

| Conceito | Arquivo proprietário | Situação |
|---|---|---|
| estados da entrega (`status`) | esqueleto JSON de `.ai/templates/delivery-state.md` | vigente |
| status de task (`tasks.*.status`) | esqueleto JSON de `.ai/templates/delivery-state.md` | vigente |
| nível de risco (`risk`) | esqueleto JSON de `.ai/templates/delivery-state.md` | vigente |
| transições e pré-condições | `.ai/agent/state-machine.md` | vigente |
| níveis (1–5) e orçamento de diff | `.ai/agent/level-policy.md` | vigente |
| status de PR (`prs.*.status`) | esqueleto JSON de `.ai/templates/delivery-state.md` | vigente |
| tipo e resolução de regressão (`regressions_detected[].type` e `.resolution`) | `.ai/templates/delivery-state.md`, seção `regressions_detected[]` | vigente |
| status de checkpoint (`human_checkpoints.*.status`) | esqueleto JSON de `.ai/templates/delivery-state.md` | vigente |
| gates humanos e condição de obrigatoriedade de cada um | `.ai/agent/human-gates.md` | vigente |
| status de follow-up (`follow_ups.*.status`) | esqueleto JSON de `.ai/templates/delivery-state.md` | vigente |
| prioridade de follow-up (`follow_ups.*.priority`) | esqueleto JSON de `.ai/templates/delivery-state.md` | vigente |
| estratégia de retenção (`artifact_retention.strategy`) | esqueleto JSON de `.ai/templates/delivery-state.md` | vigente |
| classificação de retenção de artefato (permanente \| arquivo morto \| transitório) | `.ai/skills/artifact-retention.md` | vigente |
| schema do registro de auditoria | `.ai/templates/audit-record.md` | vigente |
| padrões EARS de requisito | `.ai/templates/planning.md` (nota da seção de requisitos) | vigente |
| compatibilidade de contrato (`aditiva \| compatível \| breaking`) | `.ai/templates/planning.md` (seção Compatibilidade) | vigente |
| veredito da revisão de risco (`pode seguir \| pode seguir com as ações listadas \| não pode seguir`) | `.ai/templates/safety.md` (seção Veredito) | vigente |
| situação de artefato de planejamento (`artifacts.*`) | esqueleto JSON de `.ai/templates/delivery-state.md` | vigente |

**Nenhuma linha desta tabela está marcada `— nasce com o campo` ou `— criado na F<N>` nesta
versão.** A marca existia para vocabulário que não existia em lugar nenhum — nem aqui, nem
no esqueleto —, e ela cobria `follow_ups.*.status` e a classificação de retenção. Os dois
chegaram **junto com os seus campos e com as regras que os leem**, e a marca saiu com eles.
A regra que a marca servia continua valendo: campo no schema sem regra que o leia é campo
que o agente preenche sem consequência.

**O status de checkpoint saiu dessa condição na `v0.6.0`, o status de PR na `v0.7.0`, e os
três enums do closeout nesta versão:** os campos `follow_ups{}` e `artifact_retention{}`
passaram a existir no esqueleto e passaram a ter regra que os lê — quatro, somando
`state-closed-followup`, `followup-tracked-ref`, `backlog-ref-verifiable` e
`retention-order` —, então `follow_ups.*.status`, `follow_ups.*.priority` e
`artifact_retention.strategy` passaram a ser **vigentes**. Como todos os outros, eles são
lidos **do esqueleto JSON do template** com `json.loads`, nunca redeclarados aqui. As
constantes `CHECKPOINT_STATUS_ENUM`, `PR_STATUS_ENUM`, `FOLLOWUP_STATUS_ENUM`,
`FOLLOWUP_PRIORITY_ENUM` e `RETENTION_STRATEGY_ENUM` do verificador são confrontadas com o
esqueleto pelo check 1 de `validate-source.sh`, exatamente como `STATUS_ENUM` e
`TASK_STATUS_ENUM`.

**A classificação de retenção é a exceção, e a exceção é declarada:** o vocabulário dos três
destinos — **permanente**, **arquivo morto** e **transitório** — pertence à
**skill** (`.ai/skills/artifact-retention.md`), não ao esqueleto. O motivo é que ele não é
valor de campo nenhum: é a decisão de para onde cada artefato vai, e o que o estado registra
é a `strategy` resultante. Delegar um enum para o esqueleto quando ele não está no esqueleto
produziria um ponteiro que não resolve — a segunda regra de higiene desta tabela.

**Os três enums de revisão são a exceção, e a exceção é declarada:** `ai_review_mode`,
`ai_review_recommendation` e `pr_review_decision` são **de propriedade deste registry**, e
não do esqueleto. O motivo é que o esqueleto declara `ai_review_mode: null` — o valor do PR
ainda não revisado — e os outros dois não vivem no estado, mas em seções de artefato. O que
cada valor **significa** é o que decide a consequência, e isso mora aqui. As constantes do
verificador são confrontadas com este arquivo pelo check 1, valor por valor, do mesmo jeito
que `CONTEXT_PATTERN_STATUS`.

Pela mesma lógica, `regressions_detected[].type` e `.resolution` ficam com o **template**:
o esqueleto declara a lista **vazia**, então não há enum a extrair com `json.loads`, e o
vocabulário mora na seção que descreve a entrada.

Duas regras de higiene para esta tabela, ambas vindas de defeito real em framework
anterior:

1. **Nunca aponte para arquivo inexistente sem a marca `— criado na F<N>`.** Referência
   silenciosa para arquivo que nunca existiu sobrevive a releases porque nada checa
   links.
2. **Nunca descreva um formato que não é o real.** Delegar um enum para "o bloco YAML do
   template" quando o template é JSON produz um ponteiro que não resolve. Dado
   estruturado neste framework é **JSON**, lido com `json.load`.

## Como consumir este arquivo

Enum lido de arquivo é extraído do **esqueleto JSON do template** com `json.loads`, nunca
com regex e nunca com parser escrito à mão. Se um valor precisa ser lido por código e não
está em JSON, o formato está errado — não o leitor.
