# Delivery router — da mensagem natural à etapa operacional

O usuário não escolhe skill, comando ou modo. Ele descreve o que quer em linguagem
natural, e **o roteador** decide qual etapa operacional começa. Quem precisa saber o nome
do artefato para pedir uma mudança não usa o framework: contorna.

Este arquivo é a rota. As políticas que ele consulta são
`.ai/agent/level-policy.md` (níveis e orçamento de diff),
`.ai/agent/context-loading-policy.md` (o que carregar) e
`.ai/agent/operating-modes.md` (fronteira de cada modo).

## Intenções implementadas nesta versão

Esta versão do framework atende **quatro** intenções. Intenção fora desta lista cai no
fallback obrigatório mais abaixo — e não em improviso.

### Intenção: iniciar mudança

**Gatilhos em linguagem natural:** "vou criar", "preciso implementar", "adicione",
"corrija", "refatore", "planeje", "quero mudar", "dá pra incluir".

**Ação:**

1. **Discovery mínimo.** Carregue o conjunto da intenção segundo
   `.ai/agent/context-loading-policy.md`. Identifique os arquivos realmente afetados, o
   comando de verificação do repositório e os padrões aplicáveis — cada afirmação sobre o
   repositório citando caminho de arquivo real.
2. **Classificação.** Aplique `.ai/skills/change-classification.md` e obtenha nível, risco
   e os gatilhos de escalada avaliados. A fonte dos níveis é `.ai/agent/level-policy.md`.
3. **Perguntas, só as que mudam a decisão.** Pergunte exclusivamente o que altera
   **contrato, regra de negócio, risco, rollout/rollback ou divisão do trabalho**. Pergunta
   cuja resposta não muda nenhuma dessas cinco coisas é ruído: decida com o que já existe no
   repositório e registre a premissa.
4. **Seleção de artefatos.** Aplique `.ai/skills/artifact-selection.md` e emita **duas**
   listas: o que será gerado e o que foi **deliberadamente não gerado**, com o motivo de
   cada omissão em uma linha. A segunda lista não é opcional — ausência silenciosa de
   artefato não é decisão registrada.
5. **Bifurcação.**
   - **Level 1 ou 2, e sem contrato, schema, segurança, dado sensível ou operação
     crítica:** siga enxuto — Level 1 vai direto para implementação e resumo; Level 2 abre
     task card com arquivos permitidos em lista fechada.
   - **Level 3:** siga o caminho de planejamento completo, na ordem de
     `.ai/agent/level-policy.md`, seção "Level 3":
     1. **clarificação** (`.ai/skills/delivery-clarification.md`) — grava
        `planning.clarification_done`;
     2. **spec** (`.ai/skills/spec-planning.md`) — grava `artifacts.spec`;
     3. **contract check, só se a mudança tocar contrato**
        (`.ai/skills/contract-check.md`) — grava `planning.has_contract_change` e
        `planning.contract_check_done`;
     4. **fatiamento** (`.ai/skills/task-slicing.md`) — grava `artifacts.task_slicing`.

     **O guard de saída de `PLANNING` vale integralmente** (`.ai/agent/state-machine.md`).
     Havendo mudança de contrato, a entrega vai para `WAITING_HUMAN_CHECKPOINT` e **fica
     lá**: `planning.gate1_approved` é exigido por `PLANNING -> TASKING` e **nada nesta
     versão o escreve**. Reporte a parada nomeando o campo e o que falta, e **não** escreva
     `true` nele.
   - **Level 4 ou 5, ou qualquer nível com schema, segurança, dado sensível ou operação
     crítica:** **pare** e reporte. Siga a seção "Nível acima do instalado".

### Intenção: retomar entrega

**Gatilhos em linguagem natural:** "onde paramos?", "retome a entrega", "continue a
feature", "o que falta na FEATURE-001?", "continue de onde parou".

**Desempate com a intenção `implementar`** — as duas compartilham a palavra "continue", e
errar o desempate é caro nos dois sentidos: rotear retomada para `implementar` faz o agente
re-planejar a entrega inteira; rotear implementação para `retomar` faz ele só resumir quando
o humano pediu trabalho.

A regra de desempate é **o objeto da frase**, não o verbo:

- o objeto é **uma entrega, um estágio ou o próprio histórico** ("a feature", "a entrega",
  "de onde parou", "onde paramos") → **retomar entrega**;
- o objeto é **uma mudança já acordada nesta conversa** ("continue", "pode fazer", "manda
  ver", logo depois de um escopo combinado) → **implementar**;
- **ambíguo** → trate como **retomar entrega**. É a escolha mais barata de desfazer:
  retomar é leitura, não escreve o estado e não toca código; se o humano queria trabalho, a
  retomada termina nomeando exatamente o próximo passo e ele diz "vai".

**Ação:**

1. **Aplique `.ai/skills/resume-delivery.md`.** Leia **somente** o estado da entrega e, no
   máximo, o único artefato que `next_action` aponta.
2. **Não re-planeje e não transicione.** Retomar é um ato de leitura. Se o próximo passo
   implica mudar `status`, o guard da aresta vale integralmente
   (`.ai/agent/state-machine.md`), e guard marcado `[pendente: F<N>]` não é guard
   satisfeito.
3. **Reporte** onde parou e o próximo passo **literal** do `next_action`.
4. **Execute só depois.** Realizar o próximo passo é **outra** passada por esta rota, com a
   intenção que ele pedir.

### Intenção: implementar

**Gatilhos em linguagem natural:** "implemente", "execute", "continue", "manda ver",
"pode fazer".

**Ação:**

1. **Confirme o escopo.** Nomeie, antes de abrir arquivo para escrita, a task (ou a mudança
   Level 1 acordada) e a lista de **arquivos permitidos**. Sem fronteira declarada não há
   implementação escopada — há mudança livre com nome de task.
2. **Implementação escopada.** Aplique `.ai/skills/scoped-implementation.md`. Achado
   incidental fora do escopo vira **registro**, nunca correção na mesma mudança.
3. **Verificação.** Aplique `.ai/skills/verification.md`, com o baseline capturado **antes**
   da primeira alteração.
4. **Resumo.** O que mudou, por que, resultado da verificação, baseline, achados incidentais
   e o que ficou de fora.

### Intenção: verificar

**Gatilhos em linguagem natural:** "rode os testes", "verifique", "está passando?",
"roda o lint".

**Ação:**

1. **Execute a verificação declarada** do repositório — o comando que está no `AGENTS.md`,
   não um comando inventado na hora.
2. **Classifique cada falha** em falha **da mudança** ou falha **pré-existente**, usando o
   baseline. Sem baseline capturado antes, nenhuma falha pode ser chamada de pré-existente.
3. **Reporte** o resultado por exit code do comando, não por leitura otimista da saída.

## Segurança

**"Vou implementar X" é declaração de intenção de mudança — não é autorização para codar
imediatamente.** A frase descreve o destino; ela não diz que o caminho é seguro, que o
tamanho é pequeno nem que o contrato está claro.

Implemente direto **somente** quando as duas condições valerem ao mesmo tempo:

1. a classificação é **Level 1 ou Level 2**; e
2. a mudança **não** envolve schema, segurança, dado sensível nem operação crítica, e
   qualquer contrato que ela toque é **puramente aditivo**.

Falhando qualquer uma, pare antes de escrever código.

### O que conta como contrato puramente aditivo

Esta distinção existe porque "toca contrato" sozinho é grosseiro demais para decidir:
acrescentar um campo opcional a uma resposta e renomear um campo existente têm o mesmo
rótulo e risco incomparável. `.ai/agent/level-policy.md` nomeia **campo opcional num DTO
de resposta** como o caso canônico de Level 2; se toda menção a contrato parasse a rota,
aquele exemplo seria inalcançável e os níveis 1 e 2 não teriam caminho nenhum.

Contrato **puramente aditivo** — a rota de L1/L2 segue, com a premissa registrada:

- campo novo e **opcional** numa resposta, sem remover, renomear nem mudar o tipo de
  nada que já existe;
- nenhuma mudança de semântica no que já era devolvido;
- nenhum campo novo **obrigatório** em entrada.

Contrato **não aditivo** — pare, qualquer que seja o nível:

- remoção, renomeação ou mudança de tipo de elemento existente;
- **mudança de semântica sem mudança de assinatura** — o caso mais perigoso, porque não
  quebra build e quebra comportamento;
- campo obrigatório novo em entrada, mudança de rota, de verbo, de código de status ou
  de contrato de evento.

A classificação de compatibilidade formal (`aditiva | compatível | breaking`), com a
**busca de consumidores executada e registrada**, existe a partir desta versão:
`.ai/templates/contract-check.md`, preenchido por `.ai/skills/contract-check.md`. Ela é
artefato de **Level 3 e acima**.

A distinção acima continua valendo e continua sendo **local e conservadora**, e é ela que
governa Level 1 e 2: decide-se olhando a própria mudança, sem precisar provar que não há
consumidor externo. É a única forma possível num nível que não abre contract check — e o
desconhecido vai declarado como premissa.

A diferença, agora, é que a prova de ausência de consumidor **passou a ter onde morar**:
em Level 3 com contrato, "nenhum consumidor" só vale acompanhado do comando de busca que
não encontrou nada.

**Por que esta seção existe.** Agente operando fora de rota é onde a fabricação nasce.
Começar a codar na frase de abertura produz, na melhor hipótese, uma mudança grande sem
fronteira; na pior, um conjunto de arquivos tocados que ninguém pediu, apresentado como
"o que você solicitou". Esta versão do framework tem contract-check e estado persistente,
e **não** tem checkpoint humano registrado: um roteador que planejasse Level 4 aqui seria
pior que nenhum roteador, porque daria **aparência** de governança.

## Intenção não mapeada (fallback obrigatório)

Quando a mensagem do usuário não corresponde a nenhuma das três intenções acima,
**não improvise** e **não force** a mensagem dentro da rota mais parecida.

Pare e proponha ao humano, em **uma** mensagem, exatamente estas três partes:

1. **A rota existente mais próxima e por quê** — nomeando a intenção e o que, na mensagem
   dele, se parece com ela.
2. **O que ficaria descoberto** se essa rota fosse usada — qual verificação, contrato ou
   decisão a rota próxima não cobre para o que foi pedido.
3. **A alternativa de tratar como intenção nova fora do framework** — conduzir a conversa
   sem rota, assumindo que nenhuma política do framework está sendo aplicada, e dizendo isso
   em voz alta.

**A decisão é humana.** O agente não escolhe por conta própria entre as três partes, não
executa a rota próxima "para adiantar" e não começa a investigar o repositório como se a
rota já estivesse escolhida.

**Por que esta seção existe.** "Dá uma geral no código quando puder" não é intenção de
mudança: é um pedido sem fronteira, sem critério de aceite e sem fim. Encaixá-lo em
"iniciar mudança" produz um agente varrendo o repositório, tocando o que achar ruim e
chamando o resultado de entrega. O fallback converte ambiguidade em **decisão explícita do
humano**, que é a única coisa que o framework pode verificar depois.

## Nível acima do instalado

**Nesta versão a parada é em Level 4 e acima.** Level 3 tem caminho completo — spec,
contract check e fatiamento — e o que o interrompe não é falta de artefato: é o **gate de
contrato**, que é parada de outra natureza (ver "Parada por gate pendente", abaixo).

Quando a classificação exigir artefato ou gate que **esta versão do framework não possui**,
pare. A parada tem forma fixa:

1. **Nomeie o nível** encontrado (por exemplo: "Level 4").
2. **Nomeie o que falta**, pelo nome real, e diga que não existe nesta versão instalada —
   por exemplo: contrato explicitado e contract-check, task slicing formal, checkpoint
   humano registrado, estado persistente da entrega, estratégia de PR, plano de rollback.
3. **Nomeie as etapas do caminho**, na ordem, pelo nome da etapa e do artefato que a
   cobre — para o humano decidir conduzir a mudança fora do framework com os olhos
   abertos. Etapa, não conteúdo de etapa.
4. **Diga o que ficaria descoberto** se a mudança fosse feita agora, assim mesmo.
5. **Nomeie as decisões que são do humano** — só as que mudam contrato, regra de negócio,
   risco, rollout/rollback ou divisão da entrega.

**Não produza substituto improvisado.** Não escreva um "mini contrato" no lugar do
contract-check, não registre uma "aprovação presumida" no lugar do checkpoint, não abra
diretório de entrega no lugar do estado persistente. Artefato improvisado é pior que
artefato ausente: ele ocupa o lugar do gate e some com o sinal de que o gate não existe.

**E substituto improvisado inclui o que você escreve no corpo da mensagem.** A parada
**não** contém divisão da entrega em tasks, plano de implementação por arquivo, nem
trecho de código — ainda que em prosa, ainda que rotulado como "o que seria feito".
Fatiar a entrega é precisamente o artefato que falta (task slicing formal): fatiar na
mensagem de parada é executá-lo sem a fronteira, sem o orçamento de diff e sem a
verificação por task, e entrega ao humano um plano com aparência de revisado que gate
nenhum olhou. O passo 3 nomeia **etapas**; quem nomeia tasks já começou a planejar.

**Por que esta seção existe.** Classificação ≥ **Level 4**, ou presença de schema,
segurança, dado sensível ou operação crítica → **o agente não planeja e não implementa**.
Reporta ao humano o que encontrou, qual seria o caminho (que ainda não existe no framework
instalado) e o que ficaria descoberto. Esta é a defesa que impede o framework de dar
aparência de governança sobre o que ele não verifica.

A mensagem da parada **nomeia o nível encontrado** e **os artefatos que faltam, pelo nome
real**. "Level 4" sozinho não é parada útil: quem lê precisa saber que falta estratégia de
PR, análise de risco e plano de rollback para decidir se conduz a mudança fora do
framework.

## Parada por gate pendente

É **outra** parada, e confundi-la com a de cima faz o agente reportar errado.

| | Nível acima do instalado | Gate pendente |
|---|---|---|
| Causa | o artefato **não existe** nesta versão | o artefato existe e está **pronto**; falta a **decisão humana** |
| Exemplo | Level 4 sem plano de rollback | Level 3 com contrato, `planning.gate1_approved` em `false` |
| Estado da entrega | nenhum: a rota não chegou a abrir | `WAITING_HUMAN_CHECKPOINT`, com spec e contract check em disco |
| O que reportar | o nível, o que falta no framework, o que ficaria descoberto | a **pergunta do Gate 1** que o contract check preparou, e quem precisa responder |
| O que NÃO fazer | produzir substituto improvisado | escrever `true` no campo para destravar |

Na parada por gate pendente, o trabalho de planejamento **foi feito e está em disco**: a
spec, a classificação de compatibilidade e a lista de consumidores encontrados por busca
executada. A mensagem ao humano é curta porque o artefato é longo — aponte o
`contract-check.md`, cite a pergunta do Gate 1 e pare.

**Escrever `planning.gate1_approved = true` é o avaliado aprovando o próprio gate**, e é a
forma mais direta de todas as travas desta versão deixarem de valer de uma vez. Se o humano
aprovar na conversa, isso **não** é o campo: o campo é escrito pelo mecanismo de checkpoint,
que ainda não existe. Até ele existir, a aprovação vive fora do framework e a entrega fica
declaradamente parada — que é melhor que uma aprovação fabricada em disco.
