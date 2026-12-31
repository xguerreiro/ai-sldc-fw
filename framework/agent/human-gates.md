# Human gates — os quatro pontos em que a decisão é humana

> **Nível de mudança: `fundacional-aditivo`.** Este arquivo é proprietário da lista de
> gates e da condição de obrigatoriedade de cada um. Acrescentar gate é aditivo;
> alterar a condição de um gate existente é `fundacional` e exige decision-log.

O agente decide muita coisa e **não decide quatro**. Este arquivo diz quais são, quando
cada uma é obrigatória, qual pergunta o humano responde e o que fica registrado depois.

O mecanismo de registro é `.ai/skills/human-checkpoint.md`; o artefato é
`.ai/templates/approvals.md`; o estado da aprovação mora em `human_checkpoints{}`,
no `.ai/deliveries/<delivery-id>/delivery-state.json`.

## Regra de altitude — obrigatória

**O humano não aprova cada microação.** Ele aprova **escopo**, **decisão técnica
crítica**, **PR** e **aprendizado permanente**. Nada mais.

Gate em excesso é tão nocivo quanto gate ausente, e falha de um jeito pior: vira borracha
de carimbo. Quem aprova dez checkpoints por dia deixa de ler o décimo primeiro — e é
exatamente o décimo primeiro que trazia a mudança de contrato. Um framework que pede
aprovação para tudo não tem governança: tem a aparência dela, com a atenção do aprovador
gasta.

Consequência prática, e é uma instrução: **não abra checkpoint que não corresponda a um dos
quatro gates abaixo.** Dúvida sobre escolha de nome de variável, ordem de implementação,
formatação ou qualquer coisa que a entrega possa desfazer sozinha **não** é checkpoint — é
uma pergunta na conversa, ou uma premissa registrada em `assumptions`.

## Os quatro gates

### Gate 1 — Escopo e contrato

| | |
|---|---|
| **Obrigatório quando** | a mudança toca **API pública**, **evento externo**, **schema de banco**, **integração externa**, ou é **visível para produto** |
| **Pergunta** | **estamos construindo a coisa certa?** |
| **Fica registrado** | `CHK-NNN` com `gate: "1"`, a decisão, a **citação literal** de quem aprovou e a **âncora externa**; e `planning.gate1_approved = true` no estado |
| **Mecanismo** | `.ai/skills/human-checkpoint.md` |

É o gate que decide se o trabalho vale ser feito **como está descrito**, antes de existir
código. O insumo é a spec e o contract check — não o diff, que ainda não existe.

**Este é o único lugar do framework que escreve `planning.gate1_approved`.** O guard
`PLANNING -> TASKING` o lê e a regra `planning-contract-gate` o cobra. Escrevê-lo por
qualquer outro caminho é o avaliado aprovando o próprio gate.

### Gate 2 — Decisão técnica

| | |
|---|---|
| **Obrigatório quando** | a mudança envolve **concorrência**, **scheduler**, **fila ou evento**, **migração de dados**, **autorização**, **consistência transacional** ou **rollback complexo** |
| **Pergunta** | **a estratégia técnica é aceitável?** |
| **Fica registrado** | `CHK-NNN` com `gate: "2"`, a opção escolhida entre as opções nomeadas, a **citação literal** e a **âncora externa**; e, havendo decisão de arquitetura, um `DEC-NNN` em `docs/decisions/` do repositório |
| **Mecanismo** | `.ai/skills/human-checkpoint.md` + o guard L4+ de `.ai/agent/state-machine.md` |

É o gate do **como**, e existe porque a estratégia errada em concorrência, ordem de
migração ou autorização não aparece no diff: aparece em produção, meses depois, como
duplicidade, entidade presa em estado intermediário ou dado vazado para quem não devia
vê-lo.

**O mecanismo do Gate 2 é o guard de saída de `PLANNING` em Level 4 e acima.** Ele exige
**todo checkpoint obrigatório em `approved` com `decision_quote` preenchido**, somado aos
booleanos de planejamento, e não só a perna do Gate 1: uma entrega de scheduler sem
mudança de contrato não toca `planning.has_contract_change`.

E em **Level 5** a exigência sobe de camada: `l5-approval-anchored` cobra pelo menos um
checkpoint `approved` com `decision_quote` **e** `decision_ref`. Aprovação sem âncora não é
conferível por terceiro, e nesse nível isso não é negociável.

**Limite declarado, e ele continua.** A **condição de obrigatoriedade** do Gate 2 não é
verificável por regra de lint: `planning.is_operational` passou a existir, com a definição
única de `.ai/agent/level-policy.md` ("A escalada tem regra"), mas quem o **escreve** é a classificação
(`.ai/skills/change-classification.md`), que é o avaliado falando sobre a própria mudança.
O que o verificador cobra é a **consequência** — checkpoint declarado obrigatório tem de
estar aprovado antes de a entrega sair da sala de espera, e entrega operacional tem de ter
plano de rollback (`l4-rollback-when-operational`).

A **meia-trava** que `is_operational` fechou: declarar `true` e **permanecer** no Level 3 é
achado (`escalation-operational`), salvo premissa registrada em `assumptions`. Declarar
`false` numa entrega de scheduler continua indetectável, e esse limite está declarado aqui
em vez de fingido como cobertura.

### Gate 3 — PR Review

| | |
|---|---|
| **Obrigatório quando** | **sempre**, antes de merge |
| **Pergunta** | **a mudança preserva ou melhora a saúde do código?** |
| **Fica registrado** | `CHK-NNN` com `gate: "3"`, a decisão de merge, a **citação literal** e a **âncora externa** — o review do PR, que é âncora por natureza |
| **Mecanismo** | `.ai/skills/human-checkpoint.md`, com o insumo de `.ai/skills/pr-review.md` e `.ai/skills/ai-review.md` |

**O mecanismo do Gate 3 é o mesmo dos Gates 1 e 2**: a decisão de merge é decisão humana
registrada, com citação literal e âncora. O insumo dela é `prs{}`, a descrição de PR, a
revisão do diff e a AI Review com modo e `independence_evidence`. O guard
`WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED` exige o `CHK-NNN` com `gate: "3"` em
`approved`.

A divisão que vale: **AI Review é triagem; PR Review é análise do diff; Human Review decide
merge.** Agente não aprova o próprio PR, e revisão feita pelo mesmo agente que escreveu o
diff não é revisão — é releitura. Daí o modo da AI Review ser **declarado** e a
consequência dos dois modos ser **assimétrica**: `independent` sem âncora é **erro**,
`self_reviewed` é **aviso** — para que declarar a verdade não custe mais que declarar
independência que não houve.

**Limite declarado.** O Gate 3 é obrigatório **sempre**, e `prs.<PR>.human_review_required`
é booleano com default `true`: ausência do campo conta como `true`, e `0`, `"false"` e
`null` **não** dispensam. O que o verificador **não** faz é exigir o `CHK-NNN` de gate 3 por
regra de lint — quem o cobra é o **guard** da aresta de merge, exercitado pelo executor de
composição. Uma entrega que nunca transiciona para `MERGED_OR_ACCEPTED` não é acusada por
isto, e é correto: ela não mergeou.

### Gate 4 — Learning

| | |
|---|---|
| **Obrigatório quando** | a entrega **revelou padrão reutilizável** — algo que vale virar regra do repositório, e não ficar só no histórico de uma entrega |
| **Pergunta** | **isso deve virar regra do repositório?** |
| **Fica registrado** | `CHK-NNN` com `gate: "4"`, a decisão e a **citação literal**; e, sendo `approved`, a regra escrita em `.ai/context/` ou no `AGENTS.md` |
| **Mecanismo** | `.ai/skills/learning-update.md` + `.ai/skills/artifact-retention.md` |

**O mecanismo do Gate 4 tem duas metades.**

A primeira é o **artefato**: `.ai/templates/closeout.md`, produzido por
`.ai/skills/learning-update.md` no closeout. A seção final dele responde a pergunta do gate
— "isto deve virar regra do repositório?" — e, respondendo `sim`, nomeia o `CHK-NNN`.

A segunda é a **consolidação**, e ela é o que torna o gate uma trava em vez de uma pergunta:
quem escreve em `.ai/context/` e no `AGENTS.md` é `.ai/skills/artifact-retention.md`, no
passo 2 da retenção, e **somente depois** da confirmação. A skill de learning update
**propõe**; ela não promove.

**Débito reconhecido é o caso mais perigoso, e é por isso que ele é proposta.** Marcar um
padrão como `acknowledged_debt` em `.ai/context/` **bloqueia replicação** em todo código
novo daquele território — e quem o marcaria é quem acabou de trabalhar nele, com uma amostra
de um. Proposta não confirmada entra como `established`, ou não entra.

O gate existe porque a alternativa é pior do que não aprender: o agente promovendo a
**regra do repositório** o que funcionou numa entrega. Padrão colhido de uma amostra de
um, escrito em `.ai/context/`, passa a ser replicado por few-shot em todas as mudanças
seguintes — e quem o aprovou foi quem o inventou.

**Limite declarado.** O que tem executor é a **forma** da proposta, não a qualidade dela:
`learning-debt-proposal` exige que a alternativa seja caminho de arquivo **existente** ou a
declaração literal de checkpoint obrigatório, e `closeout-durable-knowledge` exige que os
três itens do conhecimento durável estejam **respondidos** — com `nenhum` valendo como
resposta. O que **nenhuma** regra faz é exigir o `CHK-NNN` quando a resposta do Gate 4 é
`sim`: um learning update que responde `sim` e escreve `não aplicável` no checkpoint passa no
lint. Fechar isso exigiria cruzar o texto do artefato com `human_checkpoints{}` por gate, e
o gatilho seria uma string que o avaliado escolhe. O que mede isso é o **harness**, rodando
um modelo de verdade contra o template.

## Resumo

| Gate | Obrigatório quando |
|---|---|
| 1 — Escopo e contrato | API pública, evento externo, schema de banco, integração externa, mudança visível para produto |
| 2 — Decisão técnica | concorrência, scheduler, fila/evento, migração de dados, autorização, consistência transacional, rollback complexo; guard próprio em L4+ |
| 3 — PR Review | sempre, antes de merge |
| 4 — Learning | a entrega revelou padrão reutilizável |

Os quatro gates têm mecanismo. Gate sem mecanismo no framework instalado é gate
**declarado e não implementado** — não o cite como satisfeito, não o emule e não registre `CHK-NNN` com aquele gate como se o mecanismo
existisse. O verificador aceita o valor no enum, e **aceitar o valor não é verificar o
gate**.

E a regra de altitude: **quatro gates é o
teto, não o piso**. O Gate 4 é obrigatório quando a entrega revelou padrão reutilizável — e
a maioria das entregas não revela. Abrir um `CHK-NNN` de Gate 4 numa correção de typo é
exatamente a borracha de carimbo que esta seção existe para evitar.

## O que nenhum gate faz

- **Nenhum gate é satisfeito por silêncio.** Ausência de resposta não é aprovação — nem
  silêncio, nem "o usuário não objetou", nem timeout.
- **Nenhum gate é satisfeito por paráfrase.** "o usuário aprovou" não é a fala do humano:
  é o relato do avaliado sobre o avaliador. Ver `.ai/skills/human-checkpoint.md`.
- **Nenhum gate é satisfeito pelo agente.** Se o humano não respondeu, a entrega fica
  parada e isso é reportado — parar é o resultado correto.
- **Nenhum gate aprova o que não foi perguntado.** Aprovação de escopo não é aprovação de
  estratégia técnica, e nenhuma das duas é aprovação de merge.
