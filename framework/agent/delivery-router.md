# Delivery router — da mensagem natural à etapa operacional

O usuário não escolhe skill, comando ou modo. Ele descreve o que quer em linguagem
natural, e **o roteador** decide qual etapa operacional começa. Quem precisa saber o nome
do artefato para pedir uma mudança não usa o framework: contorna.

Este arquivo é a rota. As políticas que ele consulta são
`.ai/agent/level-policy.md` (níveis e orçamento de diff),
`.ai/agent/context-loading-policy.md` (o que carregar) e
`.ai/agent/operating-modes.md` (fronteira de cada modo).

## Intenções implementadas nesta versão

Esta versão do framework atende **dez** intenções: as nove anteriores mais **atualizar
framework**, que é a única do conjunto cuja ação termina num comando que **o agente não
executa**. A primeira delas tem caminho em **todos** os cinco níveis, e o ciclo tem caminho
de `NEW` a `DONE`. Intenção fora desta lista cai no fallback obrigatório mais abaixo — e não
em improviso.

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
     crítica:** siga enxuto — Level 1 vai direto para implementação e resumo; Level 2 escreve
     a linha de fatia no `intake.md`, com arquivos permitidos em lista fechada.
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
     Havendo mudança de contrato, a entrega vai para `WAITING_HUMAN_CHECKPOINT` — e esse é
     o **único** ramo válido enquanto houver checkpoint obrigatório pendente. Abra o
     checkpoint do **Gate 1** com `.ai/skills/human-checkpoint.md`, apresente a decisão ao
     humano e **pare**. A entrega sai de lá quando a aprovação estiver registrada com a
     citação literal e a âncora externa — e **não** escrevendo `true` em
     `planning.gate1_approved`.
   - **Em qualquer nível, porta de mão única dispara a lente de spec.** Havendo contrato,
     schema, dependência nova ou escrita em terceiro (`planning.has_contract_change`,
     `has_schema_change`, `has_new_dependency`, `writes_third_party`), rode a lente
     adversarial de spec (`.ai/skills/spec-review-lens.md`) **antes** do Gate 1 — grava
     `planning.spec_review_done`. O gatilho é o risco, não o nível.
   - **Level 4:** siga o caminho de planejamento completo, na ordem de
     `.ai/agent/level-policy.md`, seção "Level 4":
     1. **lente adversarial de spec**, se houver porta de mão única;
     2. **spec**, **contract check** (se tocar contrato) e **clarificação**, como em
        Level 3;
     3. **design curto** (`.ai/templates/planning.md`, teto de 60 linhas) — grava
        `planning.design_doc_done`;
     4. **mapa da entrega** (`.ai/skills/delivery-map.md`) — grava
        `planning.delivery_map_done`;
     5. **fatiamento** (`.ai/skills/task-slicing.md`);
     6. **estratégia de PRs** (`.ai/skills/pr-strategy.md`) — grava
        `planning.pr_strategy_done`;
     7. **plano de rollback** (`.ai/skills/rollback-plan.md`), **obrigatório** quando a
        entrega é operacional — grava `planning.is_operational` e
        `planning.rollback_plan_done`.

     **O guard de saída de `PLANNING` em L4+ é bloqueante e CONJUNTIVO**
     (`.ai/agent/state-machine.md`): os três booleanos de planejamento **e** todo
     checkpoint obrigatório aprovado com citação literal. Não há caminho parcial, e cada
     campo faltante produz um achado próprio. Abra o checkpoint do **Gate 2**
     (`.ai/agent/human-gates.md`) quando a mudança envolver concorrência, scheduler, fila,
     migração, autorização, consistência transacional ou rollback complexo — e **pare**.
   - **Level 5:** o caminho do Level 4 **mais** a revisão de risco
     (`.ai/skills/risk-review.md`), que roda **antes** da aprovação humana e **antes** de
     qualquer código, **mais** a aprovação humana **ancorada**: checkpoint em `approved`
     com `decision_quote` **e** `decision_ref`. O plano de rollback é obrigatório
     **sempre**, não só quando a entrega é operacional.

     Veredito `não pode seguir` na revisão de risco **bloqueia**: não é recomendação, e
     seguir com ele é achado de `risk-review-verdict`.
   - **Escalada por operação, em qualquer nível:** scheduler novo, claim/lock/idempotência,
     evento assíncrono, risco de duplicidade, entidade presa em estado intermediário,
     migração sensível ou necessidade de rollback operacional gravam
     `planning.is_operational = true` e **sobem o Level 3 para 4**. Permanecer no Level 3
     exige a **premissa registrada** em `assumptions` (`escalation-operational`).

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

### Intenção: atualizar checkpoint

**Gatilhos em linguagem natural:** "aprovo CHK-001", "rejeito o CHK-002", "use a
alternativa B", "pode seguir com a opção A", "aprovado, mas faz o PR #42 primeiro", "não,
isso não vai agora", "pode mergear", "manda o merge".

**Esta intenção responde os Gates 1, 2 e 3.** O Gate 3 — a decisão de merge — ganhou
mecanismo nesta versão, e o mecanismo é o mesmo: a resposta do humano é **transcrita**, não
resumida, e a âncora é o review do PR, que é âncora por natureza.

**Desempate com a intenção `implementar`** — as duas compartilham "pode seguir" e "manda".
A regra é **o objeto da frase**: havendo checkpoint pendente aberto nesta entrega, e a
resposta chegando depois da pergunta dele, é **atualizar checkpoint**. Sem checkpoint
pendente, "pode seguir" é **implementar**.

**Ação:**

1. **Aplique `.ai/skills/human-checkpoint.md`, passo 3.** Registre a decisão **com as
   palavras do usuário** em `decision_quote`, e a âncora em `decision_ref` quando houver.
2. **Transcreva, não resuma.** Se ele escreveu "manda", a citação é `manda`. **Nunca**
   escreva "o usuário aprovou", "aprovou a opção 2" nem "houve consenso": a citação é a
   fala dele, e paráfrase é o relato do avaliado sobre o avaliador.
3. **Condicional é parte da decisão.** "ok, mas faz o PR #42 primeiro" é aprovação
   **condicional**: a condição entra na citação e vira dependência na coluna `Depende de`
   da linha de fatia (ou task `blocked`) ou follow-up. Nunca é
   descartada, e nunca é normalizada para "aprovado".
4. **Atualize o estado e o artefato**, e o decision-log quando houver decisão de
   arquitetura (`.ai/templates/decision-log.md`, `DEC-NNN` nunca reutilizado).
5. **Transicione só se o guard permitir** (`.ai/agent/state-machine.md`, aresta
   `WAITING_HUMAN_CHECKPOINT -> TASKING`). Rejeição leva a `BLOCKED`, e **não** a nova
   tentativa de convencimento.
6. **Não execute o próximo passo na mesma passada.** Registrar a aprovação e implementar são
   duas intenções; a segunda é outra passada por esta rota.

**O que esta intenção NÃO faz:** não decide no lugar do humano, não assume o default quando
a pergunta é de gate, e não trata silêncio como aprovação.

### Intenção: preparar PR

**Gatilhos em linguagem natural:** "abre o PR", "prepara o PR", "monta a descrição do PR",
"junta as tasks num PR", "o que entra no PR?".

**Ação:**

1. **Confira o pré-requisito, sem contorná-lo.** Todas as tasks que entram no PR em `done`,
   `verification_baseline` capturado e **nenhuma** regressão sem resolução. O guard de
   `VERIFYING_TASK -> PREPARING_PR` vale integralmente
   (`.ai/agent/state-machine.md`).
2. **Aplique `.ai/skills/pr-preparation.md`.** Declare `PR-NNN` em `prs{}` e monte a
   descrição a partir de `.ai/templates/review-record.md`.
3. **Preencha "O que este PR NÃO garante".** Vazia é reprovação, e é regra executada. Todo
   PR deixa algo de fora; o que não foi declarado como fora de garantia é lido como
   **garantido**.
4. **Declare o breaking change com os consumidores verificados.** `nenhum` só vale
   acompanhado da lista, ou da referência à tabela de consumers de `planning.md` — que é
   onde a busca executada mora.
5. **Não revise na mesma passada.** Preparar e revisar são duas intenções e dois modos.

### Intenção: revisar PR

**Gatilhos em linguagem natural:** "revisa o PR", "revise o PR 123", "dá uma olhada no
diff", "o diff está dentro do escopo?", "passa a AI review".

**Ação:**

1. **Exija o diff.** Sem o diff não há revisão de PR: há leitura de descrição, que é outra
   coisa. Se o diff não está disponível, **reporte** em vez de substituí-lo pela descrição.
2. **Triagem primeiro, e declare o modo.** Aplique `.ai/skills/ai-review.md`. A partir do
   Level 2 a revisão roda **sempre**, num **sub-agente novo**, com o **prompt fixo** da
   skill: o pedido literal, o plano e o diff, sem resumo do autor. Só é achado o que uma
   sonda descartável confirmou; uma passada de correção e nenhuma segunda revisão.
   Registre `prs.<PR>.ai_review_mode` e, sendo `independent`, a âncora em
   `prs.<PR>.independence_evidence`.
3. **Análise do diff.** Aplique `.ai/skills/pr-review.md`: escopo, critério por critério com
   evidência no diff, contrato, testes, orçamento, riscos e achados. Decida com **um** valor
   do enum.
4. **Apresente ao humano, e pare.** O merge é o **Gate 3**
   (`.ai/agent/human-gates.md`), e é decisão humana registrada pela intenção **atualizar
   checkpoint** — com `gate: "3"`, citação literal e âncora.
5. **Não conserte o diff na mesma passada.** Achado é reportado; a correção é outra passada
   pela rota.

**O que estas duas intenções NÃO fazem:** não aprovam merge, não declaram `independent` sem
âncora, e não fecham a entrega — o closeout é a intenção **fechar entrega**, e ela é outra
passada por esta rota.

### Intenção: fechar entrega

**Gatilhos em linguagem natural:** "fecha a entrega", "encerra a FEATURE-001", "pode
fechar", "terminamos essa feature", "faz o closeout", "arquiva essa entrega".

**Desempate com a intenção `verificar`** — as duas compartilham "terminamos". A regra é **o
objeto da frase**: o objeto é **a entrega** ("a feature", "a FEATURE-001", "essa entrega") →
**fechar entrega**; o objeto é **a suíte** ("os testes", "o lint") → **verificar**. Ambíguo
→ trate como **verificar**: é a escolha mais barata de desfazer, porque verificar é leitura
e fechar **remove artefato de disco**.

**Ação:**

1. **Confira tasks e PRs, sem contorná-los.** Todas as tasks em `done`, todos os PRs
   declarados em `merged` ou `closed`, e o bloco `follow_ups{}` declarado. O guard de
   `MERGED_OR_ACCEPTED -> CLOSEOUT` vale integralmente (`.ai/agent/state-machine.md`), e
   `follow_ups: {}` é a declaração "levantei e não encontrei nenhum" — a **ausência** do
   bloco é a ausência do levantamento.
2. **Confira os riscos residuais e a verificação final.** Rode o comando de verificação
   declarado e **compare com o baseline**. Falha remanescente ausente do baseline não é
   "falha conhecida": é regressão, e o destino dela é `BLOCKED_BY_REGRESSION`.
3. **Rode o AI Review final**, quando houver PR cuja triagem não tenha sido registrada
   (`.ai/skills/ai-review.md`). O modo é declarado como sempre, e `independent` exige a
   âncora.
4. **Gere o learning update** (`.ai/skills/learning-update.md`). **`nenhum` é a resposta
   mais comum e é legítima** — o teste é "isto muda o que a próxima entrega faz?". Débito
   reconhecido é **proposta** e requer confirmação humana; respondendo `sim` ao Gate 4, abra
   o checkpoint (`.ai/agent/human-gates.md`) e **pare**.
5. **Aplique a retenção** (`.ai/skills/artifact-retention.md`): classifique **cada**
   artefato em permanente, arquivo morto ou transitório.
6. **Consolide o conhecimento durável** — `docs/decisions/`, `.ai/context/`, `AGENTS.md` — e
   **grave o registro de auditoria** em `.ai/deliveries/_archive/<id>-audit.json`, com o
   bloco `metrics` de `.ai/skills/delivery-metrics.md`.
7. **Remova o transitório SÓ DEPOIS.** A ordem é guard, não convenção: `retention-order`
   acusa `transient_artifacts_removed: true` com `audit_record_path` vazio ou apontando
   arquivo que não existe. **A remoção é irreversível e o registro é a única coisa que
   sobrevive a ela.**
8. **Atualize `final_status`** com o valor que a situação pede — `closed`,
   `closed_with_required_follow_up_tracked` ou `blocked_by_required_follow_up`.

**Havendo follow-up obrigatório sem âncora externa, a entrega NÃO fecha.** Ela vai para
`BLOCKED_BY_REQUIRED_FOLLOW_UP`, e **parar é o resultado correto**. Escrever `closed` com
dívida obrigatória aberta é achado de `state-closed-followup`, e inventar um `backlog_ref`
é pior: dívida com âncora que aponta para lugar nenhum consome a sensação de ter tratado o
risco e não trata nada.

**O que esta intenção NÃO faz:** não remove nada fora do diretório da entrega, não promove
aprendizado a regra do repositório sem o Gate 4, e não reescreve registro de auditoria
fechado — correção de métrica é **evento novo** no arquivo.

### Intenção: gerar relatório de métricas

**Gatilhos em linguagem natural:** "como estão as métricas?", "quanto tempo as entregas
estão levando?", "relatório de métricas", "quanto custou a FEATURE-001".

**Ação:**

1. **Leia SOMENTE o arquivo morto** (`.ai/commands/metrics-report.md`): os
   `.ai/deliveries/_archive/*-audit.json` com bloco `metrics`, e **nada mais**. Entrega em
   andamento tem lead time que ainda não terminou, e incluí-la produz uma média que cai
   sozinha no dia seguinte.
2. **Declare quantos registros foram ignorados** por não trazer o bloco. Registro
   descartado em silêncio é a forma mais barata de uma amostra pequena parecer grande.
3. **Agrupe por level** e exiba **sempre lado a lado**: lead time (com a espera humana
   separada), custo e qualidade.
4. **Calcule tendência só com `n >= 10` no level.** Abaixo disso, imprima o dado cru e a
   frase "amostra insuficiente para tendência", **sem narrativa**.
5. **Campo `null` aparece como "sem fonte"**, nunca interpolado.

**Proibido, e as três são absolutas:** ranking ou recorte **por pessoa**, índice composto
único, e uso do relatório como **gate**. Ver
`docs/decisions/DEC-008-metrica-mede-entrega.md` no repositório do framework.

### Intenção: atualizar framework

**Gatilhos em linguagem natural:** "atualiza o framework", "upgrade", "instala a versão",
"tem versão nova do framework?", "quero ir para a v1.1.0".

**Ação:** carregue `.ai/skills/framework-upgrade.md` e siga o protocolo dela.

1. **Reporte a versão atual**, lida do lock — `.ai/framework.lock` no modo por-repo, ou o
   lock global cujo caminho está no bloco gerenciado do `AGENTS.md`. Lock ilegível é
   **parada**, não suposição.
2. **Reporte a versão alvo e as entradas do `CHANGELOG.md` entre as duas, classificadas**
   (`aditiva | compatível | breaking`), reproduzindo a classificação escrita — nunca
   deduzindo-a do texto. Entrada sem classificação é **achado**.
3. **Verifique as entregas abertas** — `final_status` nulo ou ausente, ignorando diretório
   com prefixo `_`. Havendo alguma, diga que o instalador **vai bloquear**, nomeie o
   arquivo, e apresente as **duas** saídas: concluir a entrega, ou congelar
   (`final_status: frozen`).
4. **Apresente o comando** para o humano executar.
5. **Oriente a rodar o install-check e o lint completo** depois do upgrade.

**O AGENTE NUNCA RODA O INSTALADOR.** Nem quando o humano pede "roda o upgrade" — aí a
resposta é apresentar o comando e explicar por quê. O instalador **sobrescreve arquivos do
framework dentro do repositório de alguém**, por remoção do destino seguida de cópia; o que
a torna segura é a lista de preservação, não o cuidado de quem chama.

**O que esta intenção NÃO faz:** não executa `install.sh` nem `install-global.sh`, não
escreve `final_status` para destravar o guard, não congela entrega, não move nem recria tag,
e não decide se o upgrade vale a pena — essa última depende de contexto de produto que não
está em disco.

**O que esta intenção NÃO carrega:** código, templates, `.ai/context/` e os artefatos das
entregas além do `final_status` de cada estado. É a única intenção que lê **todas** as
entregas em vez de uma, porque é o guard do instalador que decide, e ele olha todas.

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
`.ai/templates/planning.md`, preenchido por `.ai/skills/contract-check.md`. Ela é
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
"o que você solicitou".

**O Level 4 e o Level 5 ganharam caminho nesta versão, e isso NÃO relaxa esta seção — ela
fica mais importante.** Antes, o roteador parava no Level 4 e a parada era a proteção.
Agora ele planeja, e o que protege é o **guard conjuntivo** de saída de `PLANNING`: cinco
artefatos em L4, sete em L5, com aprovação humana ancorada. Implementar antes deles é o
mesmo movimento de sempre — o avaliado dispensando o próprio gate —, e o custo dele subiu
na mesma proporção do nível.

## Intenção não mapeada (fallback obrigatório)

Quando a mensagem do usuário não corresponde a nenhuma das dez intenções acima,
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

**Nesta versão NÃO existe parada por nível, e não existe parada por estágio.** Os cinco
níveis têm caminho completo, e o **ciclo** também: com o closeout, a máquina de estados
chegou a `DONE` com guard ativo em **todas** as arestas — nenhuma está `[pendente: F<N>]`. O
que interrompe uma entrega não é falta de artefato: é o **gate**, que é parada de outra
natureza (ver "Parada por gate pendente", abaixo), ou a **dívida obrigatória sem âncora**,
que é a parada nova desta versão (`BLOCKED_BY_REQUIRED_FOLLOW_UP`).

**Esta seção continua existindo, e continua sendo obrigatória**, porque a condição dela não
é o nível — é a **ausência de artefato ou gate**. E **nesta versão a lista do que falta está
VAZIA**: o closeout (follow-ups, retenção de artefato, métricas) e o **Gate 4 — Learning**
eram os dois últimos itens dela, e os dois passaram a existir com mecanismo. As duas linhas
foram apagadas, como estava previsto; a **seção** não, e é deliberado.

O motivo de ela ficar: a condição que a dispara não é "o roteiro ainda não chegou lá". É
**artefato ou gate que a classificação exige e esta versão instalada não possui** — e um
repositório filho pode estar numa versão anterior à vigente, ou o framework pode ganhar
artefato novo numa versão futura. A seção existe para o dia em que isso voltar a acontecer,
e esvaziá-la junto com a lista seria apagar a defesa junto com a dívida que ela cobria.

Quando a classificação exigir artefato ou gate que **esta versão do framework não possui**,
pare. A parada tem forma fixa:

1. **Nomeie o nível** encontrado (por exemplo: "Level 4").
2. **Nomeie o que falta**, pelo nome real, e diga que não existe nesta versão instalada —
   por exemplo: closeout da entrega, follow-up obrigatório rastreado, retenção de artefato,
   Gate 4 de aprendizado permanente.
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

**Por que esta seção existe.** Encontrar etapa que o framework instalado **não cobre** →
**o agente não improvisa**. Reporta ao humano o que encontrou, qual seria o caminho (que
ainda não existe no framework instalado) e o que ficaria descoberto. Esta é a defesa que
impede o framework de dar aparência de governança sobre o que ele não verifica — e ela não
deixou de ser necessária quando o Level 4 ganhou caminho: mudou o que a dispara.

A mensagem da parada **nomeia o que falta, pelo nome real**. "Não dá" sozinho não é parada
útil: quem lê precisa saber **qual** artefato ou gate está ausente — pelo nome do artefato e
do gate — para decidir se conduz aquela etapa fora do framework.

## Parada por gate pendente

É **outra** parada, e confundi-la com a de cima faz o agente reportar errado.

| | Nível acima do instalado | Gate pendente |
|---|---|---|
| Causa | o artefato **não existe** nesta versão | o artefato existe e está **pronto**; falta a **decisão humana** |
| Exemplo | Level 4 sem plano de rollback | Level 3 com contrato, `CHK-001` de Gate 1 em `pending` |
| Estado da entrega | nenhum: a rota não chegou a abrir | `WAITING_HUMAN_CHECKPOINT`, com spec, contract check e o checkpoint aberto em disco |
| O que reportar | o nível, o que falta no framework, o que ficaria descoberto | a **pergunta do Gate 1** que o contract check preparou, e quem precisa responder |
| O que NÃO fazer | produzir substituto improvisado | escrever `true` no campo para destravar |
| Como sai | decisão humana de conduzir fora do framework | a resposta do humano, pela intenção **atualizar checkpoint** |

Na parada por gate pendente, o trabalho de planejamento **foi feito e está em disco**: a
spec, a classificação de compatibilidade e a lista de consumidores encontrados por busca
executada. A mensagem ao humano é curta porque o artefato é longo — aponte o
bloco de contrato de `planning.md`, cite a pergunta do Gate 1 e pare.

**Escrever `planning.gate1_approved = true` à mão é o avaliado aprovando o próprio gate**, e
é a forma mais direta de todas as travas desta versão deixarem de valer de uma vez. Se o
humano aprovar na conversa, o campo **não** é escrito por isso: ele é escrito pelo mecanismo
de checkpoint, que **transcreve a fala dele** e registra a âncora — e a regra
`gate1-written-by-checkpoint` reprova o campo em `true` sem o checkpoint que o escreveu.

A diferença entre as duas coisas é exatamente a que esta seção existe para manter: aprovação
**registrada** é auditável por um terceiro; aprovação **presumida** é a palavra do avaliado
sobre si mesmo.
