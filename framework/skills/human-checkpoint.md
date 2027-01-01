---
skill: "human-checkpoint"
use_when: "Quando um dos gates de .ai/agent/human-gates.md é obrigatório e a decisão é do humano: abrir o checkpoint, apresentá-lo, e registrar a resposta com as palavras literais de quem decidiu."
loads: [".ai/templates/approvals.md", ".ai/agent/human-gates.md#Regra de altitude — obrigatória", ".ai/agent/human-gates.md#Resumo", ".ai/agent/human-gates.md#O que nenhum gate faz", "a seção do gate da vez em .ai/agent/human-gates.md, e só ela", ".ai/agent/state-machine.md#Onde os guards leem em disco", ".ai/agent/state-machine.md#Transições e guards", ".ai/agent/state-machine.md#Regra de transição", ".ai/agent/state-machine.md#A sala de espera do checkpoint", ".ai/templates/delivery-state.md"]
avoid_loading: ["o código fonte", ".ai/examples/", "docs/", "entregas que não são a ativa", "templates de implementação"]
---

# Skill: human checkpoint

## Objetivo

Transformar uma decisão humana em **artefato verificável por terceiro** — e fazer isso de
um jeito que o próprio agente não possa fabricar.

A instância se chama **`approvals.md`** e vive em
`.ai/deliveries/<delivery-id>/human-checkpoint-CHK-NNN.md`. O estado da aprovação mora em
`human_checkpoints{}`, no `delivery-state.json`.

## A hierarquia de evidência, e o teto dela

Três camadas, em ordem crescente de custo para falsificar. Conhecê-las na ordem é o que
impede confiança indevida na camada errada:

1. **`status: approved`** — **custo zero**. Não é evidência de nada. É só o campo que diz
   onde a entrega acha que está, escrito pelo mesmo agente que pediu a aprovação.
2. **`decision_quote`** — as palavras **literais** de quem aprovou. **Reduz** a
   autoatestação, porque obriga o agente a transcrever algo que ele teria de inventar
   inteiro. **Não a elimina:** quem transcreve é o avaliado.
3. **`decision_ref`** — âncora **externa e conferível**: comentário de issue, review de PR,
   id de run. É o que torna a aprovação **infalsificável**, porque mora fora do arquivo que
   o agente escreve.

**Sem âncora externa, o checkpoint é a palavra do avaliado sobre si mesmo.** Isso está
escrito no template, na seção "Limites desta evidência", e aquela seção tem **texto fixo**:
não a edite, não a resuma e não a apague.

## Entrada mínima

- O gate que está sendo acionado, pelo número, e a seção dele em `.ai/agent/human-gates.md`
  (`.ai/agent/context-loading-policy.md#Carga por seção`).
- A decisão pedida, em **uma** frase.
- Os artefatos que o humano precisa ler para decidir — caminhos, nunca o conteúdo colado.
- O estado da entrega, para saber o nível e o id do próximo `CHK-NNN`.

## Protocolo

1. **Abrir.** Crie a entrada `CHK-NNN` em `human_checkpoints{}` com `obrigatorio: true`
   (default) e `status: "pending"`, crie o artefato a partir do template, e transicione para
   `WAITING_HUMAN_CHECKPOINT`.

   **Havendo checkpoint obrigatório pendente, entrar na sala de espera é o ÚNICO ramo
   válido a partir de `PLANNING`.** O ramo `PLANNING -> TASKING` fica indisponível. Se
   entrar na sala de espera fosse opcional, quem nunca entra nunca encontra a tranca.

2. **Apresentar.** **Uma** mensagem, com a decisão pedida, as opções (quando a decisão não
   é sim/não) e o material de apoio por caminho.

   **No Gate 1, a mensagem diz a reclassificação após a spec** quando o nível mudou: de qual
   nível para qual, e, na descida, a premissa registrada em `assumptions`. É o humano que
   vê a descida antes de aprovar o contrato, e não a descoberta dela depois. **Limite
   declarado:** nenhuma regra lê o texto da mensagem do gate.

   **Não mais de uma pergunta por checkpoint.** Duas perguntas são dois checkpoints: uma
   resposta única a duas perguntas não diz qual delas foi aprovada, e a citação literal
   dessa resposta não serve de evidência para nenhuma das duas.

3. **Registrar.** Ao receber a resposta, grave no estado, na mesma escrita:
   - `status` — `approved`, `rejected` ou `pending`, do enum do esqueleto;
   - `decision` — a opção escolhida, quando havia opções nomeadas;
   - **`decision_quote` — as palavras literais de quem decidiu**;
   - `decision_ref` — a âncora externa, quando houver.

   E preencha as mesmas informações no artefato, nas seções "Decisão registrada",
   "Citação literal" e "Âncora externa".

4. **Transicionar.** Saia da sala de espera **só** quando o guard permitir
   (`.ai/agent/state-machine.md#Transições e guards`, aresta `WAITING_HUMAN_CHECKPOINT -> TASKING`): todos os

   obrigatórios em `approved`, com citação em Level 3+, e com âncora externa em Level 5 ou
   quando o repositório tem `gh`.

5. **Sendo Gate 1, grave `planning.gate1_approved = true`.** **Este é o único lugar do
   framework que escreve esse campo.** Nenhuma outra skill, nenhum outro comando e nenhum
   modo o escreve — e escrevê-lo sem o checkpoint correspondente é fabricar a aprovação que
   esta skill existe para registrar.

6. **Havendo decisão de arquitetura, abra o decision-log.** Gate 2 que escolhe entre
   estratégias técnicas produz um `DEC-NNN` em `docs/decisions/` do repositório, no formato
   de `.ai/templates/decision-log.md`. `DEC-` **nunca** é reutilizado: decisão substituída
   muda de status e aponta a substituta.

## Regras absolutas

### A citação é transcrição, não paráfrase

Copie o que o humano escreveu. Se ele escreveu "manda", a citação é `manda`.

**Nunca** escreva: "o usuário aprovou", "aprovou a opção 2", "houve consenso", "foi dado o
go". Nenhuma dessas é a fala do humano — todas são o **relato do avaliado sobre o
avaliador**, e é precisamente a construção que torna a aprovação inauditável.

A diferença não é de estilo. "o usuário aprovou" é compatível com não ter havido usuário
nenhum; `manda` não é — ou alguém escreveu aquilo, ou o agente inventou uma fala, que é uma
fabricação muito mais explícita e muito mais fácil de pegar.

### A citação nunca é retroativa

Aprovação dada **antes** de o campo existir fica **sem citação, em aviso**. Não reconstrua
de memória: citação reconstruída é fabricação, e a memória do agente sobre a fala de um
humano é exatamente a fonte que o campo existe para substituir.

### Rejeição é resultado válido

`rejected` leva a `BLOCKED`, e **não** a uma nova tentativa de convencimento. Reapresentar
a mesma decisão com outras palavras depois de um "não" é negociar com o gate.

Rejeição registrada é informação: ela diz que a entrega foi avaliada e recusada, o que é
diferente de nunca ter sido avaliada.

### Ausência de resposta não é aprovação

Nem silêncio, nem "o usuário não objetou", nem timeout, nem "ele viu a mensagem". Sem
resposta, `status` fica `pending`, a entrega fica na sala de espera e **isso é reportado**.

Parar é o resultado correto. Entrega parada com gate aberto é honesta; entrega que avançou
com gate presumido é a que ninguém consegue auditar depois.

### Condição na resposta é parte da decisão

`ok, mas faz o PR #42 primeiro` é aprovação **condicional**. A condição:

1. **entra na citação literal** — é ela que muda a entrega;
2. vira **dependência** na coluna `Depende de` da linha da task afetada (ou o `status`
   `blocked` dela, quando a condição não é outra task), ou **follow-up** registrado;
3. **nunca é descartada**, e nunca é normalizada para "aprovado".

Normalizar a fala do humano é o erro mais comum desta skill, e o mais caro: a condicional
desaparece, a entrega segue como se tivesse sido aprovada sem condição, e o humano descobre
no PR que a coisa que ele pediu primeiro não foi feita.

## Saída esperada

- `.ai/deliveries/<delivery-id>/human-checkpoint-CHK-NNN.md`, no formato do template, com a
  seção "Limites desta evidência" **presente e não editada**;
- a entrada `CHK-NNN` em `human_checkpoints{}` com `status`, `decision`, `decision_quote` e
  `decision_ref` conforme a resposta;
- sendo Gate 1 aprovado, `planning.gate1_approved = true`;
- a transição registrada em `transitions`, quando o guard permitir;
- o relato ao humano do que ficou registrado e do que ainda bloqueia.

## Limites

- **Esta skill registra a decisão; ela não a toma.** Não escolha a opção "mais razoável"
  por conta própria, não assuma o default quando a pergunta é de gate.
- **Não há dispensa por conveniência.** Checkpoint sem o campo `obrigatorio` conta como
  **obrigatório**; dispensar exige `obrigatorio: false` **booleano e explícito**, e `0`,
  `"false"`, `"no"` e `null` **não** dispensam.
- **Não cobre o Gate 3 nem o Gate 4.** Os dois estão declarados em
  `.ai/agent/human-gates.md` e os mecanismos nascem em fases posteriores. Abrir `CHK-NNN`
  com `gate: "3"` não cria a revisão de PR: cria um registro com o valor certo e o gate
  ausente.
- **A blocklist de paráfrase é blocklist, não julgamento.** O verificador reprova uma lista
  **fechada** de construções; paráfrase fora da lista passa. O que torna a aprovação
  infalsificável é `decision_ref`, e é por isso que ela é exigida sempre que o repositório
  tem `gh`.
- **Sem `gh`, a aprovação permanece auto-atestável com citação** — e isso fica **declarado**
  no artefato, em aviso, em vez de disfarçado. Não invente URL para satisfazer o campo:
  âncora fabricada é pior que âncora ausente, porque a ausência é visível.
