# Human gates — os quatro pontos em que a decisão é humana

> **Nível de mudança: `fundacional-aditivo`.** Este arquivo é proprietário da lista de
> gates e da condição de obrigatoriedade de cada um. Acrescentar gate é aditivo;
> alterar a condição de um gate existente é `fundacional` e exige decision-log.

O agente decide muita coisa e **não decide quatro**. Este arquivo diz quais são, quando
cada uma é obrigatória, qual pergunta o humano responde e o que fica registrado depois.

O mecanismo de registro é `.ai/skills/human-checkpoint.md`; o artefato é
`.ai/templates/human-checkpoint.md`; o estado da aprovação mora em `human_checkpoints{}`,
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
| **Mecanismo** | **nesta versão** (`.ai/skills/human-checkpoint.md`) |

É o gate que decide se o trabalho vale ser feito **como está descrito**, antes de existir
código. O insumo é a spec e o contract check — não o diff, que ainda não existe.

**Este é o único lugar do framework que escreve `planning.gate1_approved`.** O campo existe
desde a versão anterior, o guard `PLANNING -> TASKING` o lê e a regra
`planning-contract-gate` o cobra; antes desta versão **nada** o escrevia, e mudança de
contrato ficava declaradamente parada na sala de espera. Escrevê-lo por qualquer outro
caminho é o avaliado aprovando o próprio gate.

### Gate 2 — Decisão técnica

| | |
|---|---|
| **Obrigatório quando** | a mudança envolve **concorrência**, **scheduler**, **fila ou evento**, **migração de dados**, **autorização**, **consistência transacional** ou **rollback complexo** |
| **Pergunta** | **a estratégia técnica é aceitável?** |
| **Fica registrado** | `CHK-NNN` com `gate: "2"`, a opção escolhida entre as opções nomeadas, a **citação literal** e a **âncora externa**; e, havendo decisão de arquitetura, um `DEC-NNN` em `docs/decisions/` do repositório |
| **Mecanismo** | **nesta versão** (`.ai/skills/human-checkpoint.md`) |

É o gate do **como**, e existe porque a estratégia errada em concorrência, ordem de
migração ou autorização não aparece no diff: aparece em produção, meses depois, como
duplicidade, entidade presa em estado intermediário ou dado vazado para quem não devia
vê-lo.

**Limite declarado.** A condição de obrigatoriedade do Gate 2 **não é verificável por
regra** nesta versão: o estado da entrega não tem campo que diga "esta mudança toca
scheduler". Quem reconhece o gatilho é a classificação
(`.ai/skills/change-classification.md`, escalada por operação), e o que o verificador
cobra é a **consequência** — checkpoint declarado obrigatório tem de estar aprovado antes
de a entrega sair da sala de espera. O gatilho fica declarado aqui em vez de fingido como
cobertura.

### Gate 3 — PR Review

| | |
|---|---|
| **Obrigatório quando** | **sempre**, antes de merge |
| **Pergunta** | **a mudança preserva ou melhora a saúde do código?** |
| **Fica registrado** | `CHK-NNN` com `gate: "3"`, a decisão de merge e a **âncora externa** — o review do PR, que é âncora por natureza |
| **Mecanismo** | **declarado aqui, implementado na F6** |

**Nesta versão o Gate 3 não tem mecanismo.** O estágio de PR — `prs{}`,
`independence_evidence`, a descrição de PR e a AI Review — nasce numa fase posterior. Até
lá, as arestas `VERIFYING_TASK -> PREPARING_PR` em diante continuam marcadas
`[pendente: F6]` na máquina de estados, e **nenhum modo ativo as emula**.

A divisão que vale desde já: **AI Review é triagem; Human Review decide merge.** Agente
não aprova o próprio PR, e revisão feita pelo mesmo agente que escreveu o diff não é
revisão — é releitura.

### Gate 4 — Learning

| | |
|---|---|
| **Obrigatório quando** | a entrega **revelou padrão reutilizável** — algo que vale virar regra do repositório, e não ficar só no histórico de uma entrega |
| **Pergunta** | **isso deve virar regra do repositório?** |
| **Fica registrado** | `CHK-NNN` com `gate: "4"`, a decisão e a **citação literal**; e, sendo `approved`, a regra escrita em `.ai/context/` ou no `AGENTS.md` |
| **Mecanismo** | **declarado aqui, implementado na F8** |

**Nesta versão o Gate 4 não tem mecanismo.** O closeout — `follow_ups{}`, retenção de
artefato e métricas da entrega — nasce numa fase posterior.

O gate existe porque a alternativa é pior do que não aprender: o agente promovendo a
**regra do repositório** o que funcionou numa entrega. Padrão colhido de uma amostra de
um, escrito em `.ai/context/`, passa a ser replicado por few-shot em todas as mudanças
seguintes — e quem o aprovou foi quem o inventou.

## Resumo por situação do mecanismo

| Gate | Obrigatório quando | Mecanismo |
|---|---|---|
| 1 — Escopo e contrato | API pública, evento externo, schema de banco, integração externa, mudança visível para produto | **nesta versão** |
| 2 — Decisão técnica | concorrência, scheduler, fila/evento, migração de dados, autorização, consistência transacional, rollback complexo | **nesta versão** |
| 3 — PR Review | sempre, antes de merge | **F6** |
| 4 — Learning | a entrega revelou padrão reutilizável | **F8** |

Gate marcado com fase futura é gate **declarado e não implementado**. Não o cite como
satisfeito, não o emule e não registre `CHK-NNN` com `gate: "3"` ou `gate: "4"` como se o
mecanismo existisse: o verificador aceita o valor no enum, e aceitar o valor não é verificar
o gate.

## O que nenhum gate faz

- **Nenhum gate é satisfeito por silêncio.** Ausência de resposta não é aprovação — nem
  silêncio, nem "o usuário não objetou", nem timeout.
- **Nenhum gate é satisfeito por paráfrase.** "o usuário aprovou" não é a fala do humano:
  é o relato do avaliado sobre o avaliador. Ver `.ai/skills/human-checkpoint.md`.
- **Nenhum gate é satisfeito pelo agente.** Se o humano não respondeu, a entrega fica
  parada e isso é reportado — parar é o resultado correto.
- **Nenhum gate aprova o que não foi perguntado.** Aprovação de escopo não é aprovação de
  estratégia técnica, e nenhuma das duas é aprovação de merge.
