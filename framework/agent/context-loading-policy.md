# Context loading policy — carregar o mínimo que executa a etapa com segurança

Contexto inteiro carregado por reflexo não é cautela: é ruído caro. A política é carregar o
**menor** conjunto de arquivos capaz de executar a etapa atual com segurança — e ampliar
sob demanda, com motivo.

Esta política vale junto com `.ai/agent/delivery-router.md`: a rota diz qual etapa começou,
esta política diz o que ler para executá-la.

## Sempre carregar

Um arquivo, em qualquer intenção: o **núcleo**, que é o bloco gerido do `AGENTS.md`. Ele
traz as regras invariantes, a tabela de níveis com o orçamento de diff e a tabela "intenção
→ arquivo a carregar".

`.ai/agent/delivery-router.md`, esta política e `.ai/agent/level-policy.md` entram **por
seção** nos casos da seção "Carga completa" do núcleo (Level 3 ou mais; contrato, schema,
segurança, dado sensível ou operação crítica em qualquer nível; etapa que abre ou responde
gate), e só as seções que ela nomeia (`DEC-013`, S5). Os três entram **inteiros** só em
intenção não mapeada e em conflito entre fontes.

`.ai/agent/human-gates.md` **não** entra nessa lista, e a omissão é deliberada: ele é
carregado nas etapas que **abrem ou respondem** checkpoint, porque é lá que a condição de
obrigatoriedade de cada gate muda a decisão. Carregá-lo sempre pagaria o custo de quatro
gates em toda mudança trivial, que é a cerimônia que esta política existe para conter. E
mesmo ali ele entra por seção: a parte comum e o gate da vez (`Carga por seção`, abaixo).

## Carregar por intenção

Apenas arquivos que existem no framework instalado.

### Iniciar mudança

- `.ai/skills/context-discovery.md`
- `.ai/skills/change-classification.md`
- `.ai/skills/artifact-selection.md` e `.ai/agent/quality-model.md` — depois da
  classificação, e só do Level 2 em diante. Level 1 não gera artefato: a seleção tem
  resultado fixo (lista (a) vazia) e não precisa da skill
- `.ai/templates/intake.md` — só no Level 2, onde a classificação é registrada nele. Do
  Level 3 em diante a classificação abre o `planning.md`, carregado na etapa de planejamento

Level 3 **não** carrega os artefatos de planejamento aqui: a classificação é que diz se a
intenção segue para "Planejar Level 3", e carregar a spec antes de saber o nível é pagar o
custo do planejamento em toda mudança trivial.

### Planejar Level 3

Carregado **em etapas**, não de uma vez. A etapa que ainda não começou não tem o seu
template carregado, e os templates de Level 4 e 5 — design doc, mapa da entrega, estratégia
de PRs, revisão de risco e plano de rollback — **não** são carregados em nenhuma etapa de
Level 3: eles passaram a existir instalados, e carregá-los aqui é pagar o custo do nível
acima em toda entrega de Level 3.

| Etapa | Carregar |
|---|---|
| seleção de artefatos | `.ai/skills/artifact-selection.md` |
| clarificação | `.ai/skills/delivery-clarification.md` |
| spec | `.ai/skills/spec-planning.md` + o bloco comum de `.ai/templates/planning.md` |
| contract check (só se tocar contrato) | `.ai/skills/contract-check.md` + `.ai/templates/planning.md#Consumidores externos` e de `#Superfície afetada` a `#Decisão necessária` |
| lente adversarial de spec (só com porta de mão única: contrato, schema, dependência nova ou escrita em terceiro), antes de abrir o Gate 1 | `.ai/skills/spec-review-lens.md` + a spec da entrega |
| fatiamento | `.ai/skills/task-slicing.md` + `.ai/templates/intake.md` (Level 2) ou `.ai/templates/planning.md#Fatias` (Level 3+) |
| checkpoint de gate (quando a etapa o exige) | `.ai/skills/human-checkpoint.md` + `.ai/templates/approvals.md` + as seções de `human-gates.md` do gate da vez |
| escrita do estado | `.ai/templates/delivery-state.md` — só quando o estado for gravado |
| guard de transição | as seções de `state-machine.md` da aresta — antes de escrever `status` |

Mais `.ai/agent/registry.md#Esquemas de ID` **uma vez**, na etapa da spec, pela faixa de `REQ-`
(`001`–`099` funcional, `100`+ não funcional) e pela regra de não reutilização.

**Não carregue o código fonte nesta intenção.** Planejar lê o resultado do discovery, que já
citou os caminhos reais; reabrir os arquivos é refazer o discovery dentro do planejamento, e
é o jeito mais rápido de a spec descrever o **como** em vez do **quê**.

### Planejar Level 4 e 5

Carregado **em etapas**, como o Level 3, e na **ordem do fluxo** — que começa pela lente,
não pela spec. A etapa que ainda não começou não tem o seu template carregado.

| Etapa | Carregar |
|---|---|
| lente adversarial de spec | `.ai/skills/spec-review-lens.md` + a spec da entrega |
| spec | `.ai/skills/spec-planning.md` + o bloco comum de `.ai/templates/planning.md` |
| contract check (só se tocar contrato) | `.ai/skills/contract-check.md` + `.ai/templates/planning.md#Consumidores externos` e de `#Superfície afetada` a `#Decisão necessária` |
| design | `.ai/templates/planning.md#Abordagem escolhida`, `#Alternativas descartadas`, `#Fluxo` e `#Observabilidade`; `#Estado e concorrência` só com scheduler, fila, lock, claim ou idempotência |
| mapa da entrega | `.ai/skills/delivery-map.md` + `.ai/templates/planning.md#Fases`, `#Checkpoints`, `#Estratégia de verificação`, `#Critério de conclusão` e `#Riscos da entrega`; `#Tasks paralelas` sob a condição da marca do cabeçalho |
| fatiamento | `.ai/skills/task-slicing.md` + `.ai/templates/planning.md#Fatias` |
| estratégia de PRs | `.ai/skills/pr-strategy.md` + `.ai/templates/planning.md#PRs planejados e ordem de merge` e `#Compatibilidade entre PRs`; `#Dependência externa` sob a condição da marca do cabeçalho |
| checkpoint de gate | `.ai/skills/human-checkpoint.md` + `.ai/templates/approvals.md` + as seções de `human-gates.md` do gate da vez |
| plano de rollback | `.ai/skills/rollback-plan.md` + `.ai/templates/safety.md` |
| revisão de risco (Level 5, e L4 com segurança/dado sensível) | `.ai/skills/risk-review.md` + `.ai/templates/safety.md` |
| dependência entre entregas | `.ai/skills/cross-delivery-dependency.md` + o estado das **outras** entregas ativas |
| detecção de breaking change | `.ai/skills/breaking-change-detection.md` + o bloco de contrato de `planning.md` da entrega |
| escrita do estado | `.ai/templates/delivery-state.md` — só quando o estado for gravado |
| guard de transição | as seções de `state-machine.md` da aresta — antes de escrever `status` |

**A lente adversarial de spec não recebe código.** É exigência de protocolo, não
preferência. Ela recebe a spec, os contextos aplicáveis, a classificação e o
contract-check quando houver, **e nada mais**. Abrir o código ali troca a pergunta: o
revisor passa a julgar **viabilidade de implementação**, que é a pergunta do design, e o
requisito ruim atravessa a revisão sem ninguém tê-lo lido **como requisito**.

Ela também **não recebe a opinião de outra revisão**. O isolamento é o que a torna útil: uma
lente que já sabe o que o design concluiu confirma o design.

E é a mesma razão pela qual ela roda **antes** do Gate 1, e não depois: requisito ruim que
passa custa a **entrega inteira**; código ruim que passa custa um PR.

**A revisão de risco também não recebe código**, pelo mesmo motivo e com uma consequência
própria: ela roda antes de qualquer implementação, e o que ela avalia é a **superfície**
descrita pelo design, não o diff — que ainda não existe.

Mais `.ai/agent/registry.md#Esquemas de ID` **uma vez**, na etapa da spec, pela faixa de `REQ-` e pelo
esquema `RISK-NNN` dos riscos que o design e o mapa declaram.

**Não carregue a entrega inteira para planejar uma etapa dela.** O mapa não precisa do
contract-check; a estratégia de PRs não precisa da revisão de risco. Carregar os sete
artefatos de uma vez é pagar o Level 5 completo em cada etapa dele.

## Carga por seção

`.ai/agent/registry.md`, `.ai/agent/state-machine.md` e `.ai/agent/human-gates.md` nunca
entram inteiros numa etapa: carregue só as seções da linha dela. A seção vai do cabeçalho
até o próximo cabeçalho de mesmo nível ou acima.

| Etapa | Seções |
|---|---|
| spec, lente adversarial de spec, contract check | `.ai/agent/registry.md#Esquemas de ID` |
| escrita de campo com enum do registry, pela skill que o escreve | AI Review: `.ai/agent/registry.md#ai_review_mode` e `.ai/agent/registry.md#ai_review_recommendation` · PR Review: `.ai/agent/registry.md#pr_review_decision` · retenção: `.ai/agent/registry.md#delivery_final_status` · learning update e retenção: `.ai/agent/registry.md#context_pattern_status` |
| guard de transição, toda aresta | `.ai/agent/state-machine.md#Onde os guards leem em disco`, `.ai/agent/state-machine.md#Transições e guards` e `.ai/agent/state-machine.md#Regra de transição` |
| aresta que entra em `WAITING_HUMAN_CHECKPOINT` ou sai dele | mais `.ai/agent/state-machine.md#A sala de espera do checkpoint` |
| saída de `PLANNING` em Level 4 e 5 | mais `.ai/agent/state-machine.md#O preço do Level 4 e 5, e por que ele é conjuntivo` |
| de `VERIFYING_TASK -> PREPARING_PR` até `-> MERGED_OR_ACCEPTED` | mais `.ai/agent/state-machine.md#O estágio de PR, e as duas autoavaliações que ele fecha` |
| de `MERGED_OR_ACCEPTED -> CLOSEOUT` até `DONE`, e a volta de `BLOCKED_BY_REQUIRED_FOLLOW_UP` | mais `.ai/agent/state-machine.md#O estágio de fechamento, e a dívida decorativa que ele fecha` |
| aresta que entra em `BLOCKED*` | mais `.ai/agent/state-machine.md#Estados BLOCKED_BY_*` e `.ai/agent/state-machine.md#Visibilidade de bloqueio` |
| escrita do estado ao integrar sub-branches por task | `.ai/agent/state-machine.md#Escrita multi-dev`, junto do template do estado |
| checkpoint de gate, ao abrir ou responder | a parte comum — `.ai/agent/human-gates.md#Regra de altitude — obrigatória`, `.ai/agent/human-gates.md#Resumo` e `.ai/agent/human-gates.md#O que nenhum gate faz` — e só o gate da vez: `.ai/agent/human-gates.md#Gate 1 — Escopo e contrato`, `.ai/agent/human-gates.md#Gate 2 — Decisão técnica`, `.ai/agent/human-gates.md#Gate 3 — PR Review` ou `.ai/agent/human-gates.md#Gate 4 — Learning` |

## Um template de planejamento, lido por seção

`.ai/templates/planning.md` é **um** template; cada etapa lê dele só as seções da sua linha
acima, sob o gatilho que as torna obrigatórias no artefato, que não muda.

1. **Ponteiro.** `arquivo#Título` é a seção `##` cujo cabeçalho, sem a marca
   `(OBRIGATÓRIA…)` ou `(OPCIONAL…)`, é exatamente `Título`. `#Título` sozinho é do arquivo
   já nomeado na célula; "de `A` a `B`" inclui as duas e as do meio. Em `loads:`, cada
   item é um ponteiro só, sem intervalo nem condição; a condição de uma seção `OPCIONAL` é a
   da marca do cabeçalho, e o intervalo vem num item de texto sem `#`, seguido dos dois
   ponteiros das pontas.
2. **Bloco comum:** a nota de uso e as seções de `#Nível e risco` a
   `#Verificação — TASK-<NNN>`, menos `#Consumidores externos`. Lido **uma** vez na fase de
   planejamento.
3. **Seção sem gatilho não é lida**, nem "para conferir": o nível é que decide, não o que
   está carregado (`.ai/skills/artifact-selection.md`).

**Limite declarado:** nenhum executor mede quais seções uma etapa carregou.

### Revisar spec

- `.ai/deliveries/<delivery-id>/planning.md` — a spec, e é o artefato central;
- `.ai/deliveries/<delivery-id>/delivery-state.json` — para o nível e as tasks declaradas,
  que é o que a rastreabilidade afirma;
- `.ai/deliveries/<delivery-id>/planning.md` — **só** se a spec tocar contrato;
- os arquivos de `.ai/context/` cujos temas a spec toca, pela tabela por tema mais abaixo,
  e pela **regra de leitura em dois tempos**.

**Nunca código.** Revisar spec é avaliar se o requisito está certo, não se a implementação
o cumpre — ela não existe ainda. Abrir o código aqui troca a pergunta: o revisor passa a
julgar viabilidade de implementação, que é a pergunta do design, e o requisito ruim
atravessa a revisão sem ninguém tê-lo lido como requisito.

E requisito ruim que passa custa a entrega inteira; código ruim que passa custa um PR.

### Atualizar checkpoint

- `.ai/skills/human-checkpoint.md` — o protocolo de registro;
- `.ai/templates/approvals.md` — **só** o artefato do checkpoint que está sendo
  respondido;
- `.ai/deliveries/<delivery-id>/delivery-state.json` — para o nível, que decide quais
  camadas de evidência são exigidas, e para o bloco `human_checkpoints{}`;
- as seções de `human-gates.md` do gate respondido (`Carga por seção`);
- as seções de `state-machine.md` da aresta que sai da sala de espera (`Carga por seção`) —
  antes de escrever `status`;
- `.ai/templates/decision-log.md` — **só** quando a resposta carrega decisão de arquitetura.

**Nada mais, e em particular: não recarregue a spec nem o contract check.** A decisão já foi
apresentada ao humano com o material de apoio; reabrir os artefatos no momento de
**registrar** a resposta é refazer a apresentação, e é o reflexo que produz um agente
reinterpretando a decisão em vez de transcrevê-la.

**Nunca o código.** Registrar uma aprovação não é avaliar a implementação — ela não existe
ainda.

### Preparar PR

- `.ai/skills/pr-preparation.md`
- `.ai/templates/review-record.md`
- as **linhas de fatia** das tasks que entram neste PR, e **só** elas;
- as seções **`Verificação — <TASK>`** dessas tasks, no `planning.md` — é de lá que vêm as
  contagens e as evidências, **medidas**;
- `.ai/deliveries/<delivery-id>/planning.md` — **só** se a entrega tiver um;
- `.ai/deliveries/<delivery-id>/delivery-state.json` — para `prs{}` e para o
  `verification_baseline`.

**Não carregue os relatórios das tasks que não entram neste PR.** Cada PR é pequeno e coeso,
e a lista de `tasks` é a fronteira declarada; carregar o resto é pagar a entrega inteira
para descrever uma parte dela.

### Revisar PR

- `.ai/skills/ai-review.md` + `.ai/templates/review-record.md`
- `.ai/skills/pr-review.md` + `.ai/templates/review-record.md`
- **o diff do PR** — é o artefato central, e sem ele a revisão não acontece;
- a **linha de fatia** de cada task incluída, pelos arquivos permitidos, e os critérios da
  spec;
- `.ai/deliveries/<delivery-id>/planning.md` — **só** se a entrega tiver um;
- os arquivos de `.ai/context/` cujos temas o **diff** toca, pela tabela por tema mais
  abaixo, e pela regra de leitura em dois tempos.

**Em Level 4 e 5, a seção `Verificação` do autor não entra no carregamento inicial da AI
Review.** É exigência de protocolo, não preferência: o relatório é a **narrativa de quem
escreveu o código**, e lê-lo primeiro substitui a pergunta "o que este diff faz?" pela
pergunta "o diff confirma o que o relatório diz?" — e a segunda é muito mais fácil de
responder sim. Ele é carregado **depois** de a opinião estar formada, e só se for preciso.

Pelo mesmo motivo, a partir do Level 2 a AI Review roda em **sub-agente novo**, com o prompt
fixo de `.ai/skills/ai-review.md`: contexto que não carrega as premissas do autor. O modo fica declarado em `prs.<PR>.ai_review_mode`, e
`independent` exige a âncora.

### Implementar

- `.ai/skills/scoped-implementation.md`
- `.ai/skills/verification.md`
- a linha de fatia da mudança corrente, quando existir

### Verificar

- `.ai/skills/verification.md`
- a seção "Comandos do repositório" do `AGENTS.md`
- `.ai/templates/delivery-state.md` — **só em Level 3+**, e **só** para gravar o
  `verification_baseline{}` e as entradas de `regressions_detected[]`. Em Level 1 e 2 o
  estado é opcional e o baseline vive no resumo da mudança.

### Retomar entrega

- `.ai/skills/resume-delivery.md`
- `.ai/deliveries/<delivery-id>/delivery-state.json` — o estado, e **só** o estado
- **no máximo UM** artefato adicional: o que `next_action` aponta

Nada mais. **Não** recarregue discovery, classificação, fatias antigas nem relatórios
de tasks já concluídas: o estado existe exatamente para que a retomada não custe a entrega
inteira. Recarregar tudo "para ter contexto" é o reflexo que esta política existe para
conter, e numa retomada ele é mais caro do que em qualquer outra intenção — porque a
entrega acumulou artefato.

Se o `next_action` não aponta artefato nenhum (é um comando, por exemplo), o conjunto
carregado é **um arquivo só**.

### Fechar entrega

- `.ai/deliveries/<delivery-id>/delivery-state.json` — o estado, pelos `follow_ups{}`,
  `decisions[]`, `risks[]` e pela cadeia de `transitions` de onde sai o lead time;
- `.ai/skills/artifact-retention.md` + `.ai/templates/closeout.md`;
- `.ai/skills/learning-update.md` + `.ai/templates/closeout.md`;
- `.ai/skills/delivery-metrics.md` + `.ai/templates/audit-record.md` — **só** na etapa que
  grava o registro de auditoria;
- os **`ai-review-<PR>.md`** da entrega, quando houver AI Review final a rodar;
- as seções de `human-gates.md` do Gate 4 (`Carga por seção`) + `.ai/skills/human-checkpoint.md`
  — **só** quando a resposta do Gate 4 é `sim`;
- as seções de `state-machine.md` da aresta (`Carga por seção`) — antes de escrever `status`.


**Durante o closeout não se recarregam as reviews intermediárias completas.** É a regra
desta entrada, e ela é o oposto do reflexo: o fechamento parece o momento de "reler tudo
para não esquecer nada", e é o momento em que a entrega acumulou **todo** o artefato que ela
vai ter. O que das reviews importa no fechamento já está no closeout e nos achados
incidentais das tasks; reabri-las é pagar a entrega inteira para fechá-la — exatamente o
custo que a retomada evita, na intenção mais cara de todas para se errar.

**Nunca o código.** Fechar não é implementar nem revisar. A única leitura de disco que o
closeout faz fora dos artefatos é **conferir que o registro de auditoria existe**, porque a
ordem da retenção é guard.

### Gerar relatório de métricas

- **SOMENTE** os `.ai/deliveries/_archive/*-audit.json` do arquivo morto;
- `.ai/commands/metrics-report.md` + `.ai/skills/delivery-metrics.md`.

**Nunca entregas em andamento.** Entrega aberta tem lead time que ainda não terminou, e
incluí-la produz uma média que cai sozinha no dia seguinte. É a única intenção do framework
que lê o arquivo morto, e é a única que **não** lê o diretório da entrega ativa.

**Nada mais.** Não o código, não as reviews, não as fatias, não o `.ai/context/`. O
registro de auditoria existe precisamente para que o relatório não precise da entrega.

### Atualizar framework

- o **lock de instalação**: `.ai/framework.lock` no modo por-repo, ou o lock global cujo
  caminho está no bloco gerenciado do `AGENTS.md`;
- `.ai/skills/framework-upgrade.md` — o protocolo;
- o `CHANGELOG.md` **da origem do framework**, para as entradas entre a versão atual e a
  alvo, com a classificação de cada uma;
- **todo** `.ai/deliveries/*/delivery-state.json` do repositório — e só o campo
  `final_status` de cada um importa aqui.

É a única intenção que lê **todas** as entregas em vez de uma, e a razão é o guard: entrega
aberta bloqueia o upgrade, e saber de uma só delas produziria um relatório que o instalador
contradiz no primeiro segundo.

**Nada mais. Nem código, nem templates, nem `.ai/context/`, nem os outros artefatos das
entregas.** Upgrade não é mudança de código: nada nesta intenção decide implementação.

**E o agente não executa o instalador.** Ver `.ai/skills/framework-upgrade.md`.

### Intenção não mapeada

- `.ai/agent/delivery-router.md`, seção "Intenção não mapeada (fallback obrigatório)"

Nada mais. O fallback termina numa pergunta ao humano, não numa investigação do
repositório.

## Carregar `.ai/context/` sob demanda, por tema

`.ai/context/` é conhecimento do repositório, escrito por humano. **Não** se carrega
inteiro. Carregue o arquivo do tema que a etapa toca:

| Tema da mudança | Quando carregar |
|---|---|
| API, DTO, controller | a mudança cruza a borda de entrada do sistema |
| banco, migration, repository | a mudança lê ou grava dado persistido |
| evento, fila | a mudança produz ou consome mensagem |
| scheduler, concorrência | a mudança roda fora de requisição, ou concorre |
| estratégia de teste | a mudança precisa decidir **onde** o teste mora |
| decisão arquitetural ampla | a mudança contradiz, ou depende de, uma decisão registrada |

**Regra de leitura em dois tempos:** leia primeiro a seção `## Resumo` do arquivo.
Prossiga para o resto **só** se o resumo indicar relevância para a etapa atual. Resumo que
não se relaciona com a mudança encerra a leitura daquele arquivo — e isso é um resultado,
não uma omissão.

**Arquivos `*.summary.md` são proibidos** em `.ai/context/`. Resumo de resumo desatualiza
sem que nada acuse, e passa a ensinar o repositório errado por few-shot. Se encontrar um,
**trate como resíduo e reporte**: não o leia como fonte, não o atualize e não o use para
decidir.

## Nunca carregar por padrão

- `docs/` do repositório filho;
- `.ai/docs/` — a documentação de **funcionamento** do framework (`GUIA.md`,
  `REFERENCIA.md`, `PROBLEMAS.md`). Ela é carregada **só** quando um humano pergunta como o
  framework opera, e nunca como contexto de uma etapa de entrega: ela descreve o processo,
  não o repositório, e carregá-la por reflexo paga o custo de três arquivos de processo em
  toda mudança;
- `.ai/examples/`;
- `.ai/deliveries/_archive/` — diretório com prefixo `_` não é entrega. **Uma** intenção o
  lê, e só ela: "gerar relatório de métricas". Fora dela, o arquivo morto é ruído caro —
  ele guarda o rastro de entregas que terminaram, e nenhuma decisão da entrega corrente
  depende dele;
- entregas que **não** sejam a ativa;
- templates não usados na etapa atual;
- skills não relacionadas à intenção roteada.

"Por padrão" significa: sem um motivo nomeado na etapa. Com motivo nomeado — o usuário
pediu, ou a etapa depende daquele arquivo — carregue e diga por quê.

## Skills locais do time

`.ai/skills/local/` é classe **REPOSITÓRIO**: o time é o dono, e o upgrade do framework
**nunca** toca aquele diretório. O índice é `.ai/skills/local/INDEX.md`, com uma linha por
skill e o **gatilho** que a torna aplicável.

**Em cada etapa, antes de executar, verifique:**

1. `.ai/skills/local/INDEX.md` **existe**?
2. Ele tem entrada cujo **gatilho é compatível com a intenção atual**?

Sendo as duas sim: **carregue a skill local nomeada por aquela entrada e aplique-a**, junto
com o conjunto da etapa — não em lugar dele. Sendo qualquer uma não: siga sem ela, e isso é
um resultado, não uma omissão.

A verificação é **por etapa**, não uma vez por conversa: a intenção muda ao longo de uma
entrega, e um gatilho que não casava na spec pode casar na preparação do PR.

**Carregue a skill local, nunca o diretório inteiro.** O índice existe para que o
carregamento custe um arquivo pequeno em vez de todos — é a mesma razão da seção `## Resumo`
em `.ai/context/`.

### O limite, e ele é da mesma natureza do anti-bypass

Skills locais são **complementares** às do framework. **Não substituem nem sobrepõem gate,
guard ou checkpoint obrigatório.** Skill local que contradiz uma regra do framework é
**conflito**: pare e reporte — nomeando a skill local, a regra do framework que ela
contradiz e a etapa que estava em curso.

Não é precedência. A hierarquia de autoridade do `AGENTS.md` põe `.ai/skills/*` acima de
`.ai/context/*` e abaixo de `.ai/agent/*`, e uma skill local mais **específica** não é por
isso mais **autoritativa**: especificidade decide qual arquivo descreve melhor a situação,
nunca qual gate pode ser dispensado.

Consequência negativa aceita: uma skill
local **pode** contradizer o framework em silêncio se ninguém ler o conflito, porque ela não
passa por nenhuma trava do catálogo. "Pare e reporte" é mitigação cumprida por quem lê, não
trava cumprida por executor.

## Propriedade do carregamento (anti-bypass)

O carregamento de `.ai/skills/*` é propriedade **exclusiva** de
`.ai/agent/delivery-router.md` e desta política. Skill é carregada porque a **rota** pediu,
nunca porque um mecanismo de descoberta a achou parecida com a conversa.

**Nunca registre `.ai/skills/` como diretório de skills auto-descobríveis de um agente.**
Nem em configuração de ferramenta, nem em caminho de busca, nem em instrução do tipo "leia
todas as skills disponíveis". **Isso vale igualmente para `.ai/skills/local/`**, e vale
**mais**: a skill local não passou por nenhuma das travas do framework — ela não tem regra
no catálogo, não tem caso falsificante e não tem exemplar conforme —, então o que a mantém
dentro da governança é exclusivamente o fato de ser carregada pelo gatilho declarado no
índice. Descoberta autônoma remove a única coisa que a limita.

A razão é concreta: descoberta autônoma carrega skill **fora da intenção roteada**. Uma
skill carregada por semelhança de texto traz consigo o seu protocolo, e esse protocolo
passa a rodar sem ter passado pela classificação de nível, pelos gates e pelos checkpoints
que a rota aplicaria. O resultado é um agente executando procedimento de entrega com a
governança desligada — **bypass silencioso**, que não aparece em nenhum artefato porque
nenhum artefato foi criado.

**Se detectar carregamento de skill não previsto pela rota atual, pare e reporte.** Nomeie
a skill, de onde ela veio e qual etapa estava em curso. Não continue "já que ela está
carregada".

## Regra de compactação

Quando a conversa ficar longa e for preciso compactar, **preserve**:

- o **objetivo** da mudança corrente;
- as **decisões** tomadas e as premissas registradas;
- o **status**: o que já foi feito, o que falta;
- os **riscos** e os pontos abertos;
- os **comandos de verificação** e o **baseline** capturado;
- o **próximo passo**.

**Não repita artefato completo sem necessidade.** Fatias, classificação e relatório
estão em disco: referencie o caminho em vez de recolar o conteúdo. Conteúdo recolado
compete com o arquivo real pela autoridade, e a cópia na conversa é a que fica velha.
