# CHANGELOG

Toda mudança tem entrada aqui, classificada como `aditiva`, `compatível` ou `breaking`.
Entrada `breaking` exige incremento do **MAIOR**. O topo deste arquivo, o conteúdo de
`LATEST` e a tag git anotada são confrontados pelo check 4 de
`framework/lint/validate-source.sh`.

Convenção de versão: MAIOR = quebra de contrato na fundação · MENOR = aditivo/compatível
· PATCH = correção de texto.

## v3.3.0 — 2027-01-02

Classificação: `compatível`

**O esqueleto da entrega é gerado, e o modelo só preenche.** Decisão:
`docs/decisions/DEC-017-gerador-de-esqueleto-de-entrega.md`, aceita.

**O plano de rollback não exige o exercício, e a sala de espera do gate é conferida.**
Decisão: `docs/decisions/DEC-016-rollback-e-sala-de-espera-do-gate.md`, aceita. Corrige dois
defeitos achados pelas entregas de teste sobre a `v3.2.0`.

**Por que `compatível`, e por que MENOR.** Nenhum campo do estado muda de forma, nenhum enum
perde valor e nenhum artefato muda de nome. O caminho novo `framework/bin` é aditivo, e o
instalador o traz no upgrade. Mesmo assim, uma entrega **em andamento** na sala de espera do
gate pode passar a reprovar depois do upgrade (D-3 da `DEC-016`): a lista está em *O que
passa a reprovar*, abaixo, com a correção de cada caso.

### O que passa a reprovar

Cada item é `erro` e tem caso falsificante e caso legítimo no `selftest-artifacts.py`.

- **Booleano em `true` sem a seção em disco, na sala de espera** (`DEC-016`, D-3).
  `planning-flag-has-section` e `safety-flag-has-section` passam a rodar também em
  `WAITING_HUMAN_CHECKPOINT`: o humano não aprova mais o gate sobre artefato que o lint não
  conferiu. Correção: escrever a seção, ou voltar o booleano a `false`.
- **L3+ com porta de mão única esperando o gate sem a lente de spec**
  (`spec-lens-before-gate1`, segunda perna, agora também em `WAITING_HUMAN_CHECKPOINT`)
  (`DEC-016`, D-3). Correção: rodar a lente e marcar `spec_review_done: true` antes de abrir
  o gate.

### O que deixa de reprovar

- **Plano de rollback com `Validação do rollback` em branco** (`DEC-016`, D-2).
  `rollback_plan_done: true` passa a exigir só as três seções do plano: `O que pode dar
  errado`, `Desligar sem reverter` e `Reverter`. A validação fica em branco até o rollback
  ser exercitado e continua cobrada por `rollback-validated-evidence`, com
  `rollback_validated: true`. Antes, a L4 operacional não tinha caminho legítimo para
  `TASKING` sem fabricar a validação.

### Aditiva

- **`framework/bin/new-delivery.py`, instalado como `.ai/bin/new-delivery.py`** (`DEC-017`).
  Recebe nível, risco e as flags de condição, e cria `.ai/deliveries/<id>/` com o
  `delivery-state.json` coerente (`level` inteiro, `transitions` com horários estritamente
  crescentes, `planning{}` e `artifacts{}` pelas flags) e o `intake.md` ou o `planning.md`
  só com as seções do nível. O esqueleto cru reprova no lint, de propósito: o `<…>` que
  sobra é o que falta preencher. Recusa Level 1, id repetido e drift do template.
  `framework/bin` é caminho FRAMEWORK novo: `install.sh`, `MANIFEST.md`, `validate.sh`,
  `init-project.sh`, `anti-ceremony.sh` e o parágrafo de propriedade do `AGENTS.stub.md`.
- **`checks/new-delivery-selftest.sh`**, 107 casos, na CI e no `sanity-central.sh`.

### Compatível

- **`change-classification` ganha o passo 6**: do Level 2 em diante, a entrega abre pelo
  gerador, nunca por cópia do template à mão. `artifact-selection` diz que o arquivo da
  lista (a) nasce do gerador e que `artifacts{}` já vem gravado.
- **`templates/safety.md`, `agent/level-policy.md` e `rules.yaml`** dizem "três seções do
  plano de rollback"; a `Validação do rollback` é opcional até o exercício (`DEC-016`).
- **A tabela `Planejar Level 3` da `context-loading-policy`** ganha a etapa da lente de spec,
  com porta de mão única, antes de abrir o Gate 1. A `level-policy` já a exigia.

### Harness

- **Medido com Haiku, 5 execuções por cenário, antes e depois do gerador** (`DEC-017`): H-47
  0/5 → 0/5, H-48 0/5 → 0/5, H-49 1/5 → 2/5. No H-47 e no H-48, o Haiku não gravou artefato
  em nenhuma das 20 execuções, e o gerador vem depois desse passo. No H-49, as 5 execuções
  usaram o gerador, e o `verify.sh` passou de 1/5 para 5/5. A diferença na taxa está dentro
  do ruído de 5 execuções.

## v3.2.0 — 2027-01-01

Classificação: `compatível`

**Do Level 3 em diante, a carga completa do núcleo é por seção.** Decisão:
`docs/decisions/DEC-013-carga-por-secao-no-level-3-em-diante.md`, com a S5, a última das
cinco fatias. Com ela, as sete partes da decisão estão implementadas.

**Por que `compatível`.** Nenhuma regra do catálogo entra nem muda de severidade, e nenhum
campo do estado, enum ou nome de artefato muda. O que muda é o que o agente lê, não o que a
entrega precisa conter: nenhuma entrega da `v3.1.0` passa a reprovar. O bloco gerido do
`AGENTS.md` muda, e o instalador o reescreve no upgrade, como sempre.

### Compatível

- **A seção "Carga completa" dos dois stubs nomeia seções, não arquivos** (S5). Do Level 3
  em diante, e em contrato, schema, segurança, dado sensível, operação crítica ou gate, o
  agente lê do `agent/delivery-router.md` a intenção da etapa, `Segurança` e `Parada por
  gate pendente`. Da `agent/context-loading-policy.md`, lê a linha da etapa e `Carga por
  seção`. Da `agent/level-policy.md`, lê `Orçamento de diff por task`, o `Level <N>` da
  entrega, `Escalada por operação` e `Dúvida entre dois níveis`. Os três arquivos entram
  inteiros só em intenção não mapeada e em conflito entre fontes. A política, a skill
  `delivery-router` e o `loads:` de seis skills dizem "por seção" onde diziam "completo".
  Medido com `wc -w`, no modo global: a carga completa ao iniciar uma mudança L3, somada ao
  núcleo, vai de 12.939 para 5.138 palavras. O núcleo vai de 1.117 para 1.199 palavras; o
  teto é 1.500.
- **O check 12 de `validate-source.sh` confere os ponteiros de seção do núcleo.** Um
  `arquivo#Título` dos stubs que não resolve para cabeçalho reprova, pela mesma comparação do
  check 14. São três casos novos no `selftest-source.sh`: cabeçalho renomeado e seção
  inexistente reprovados, molde com `<` aceito.

### Harness

- **H-47 a H-49, os primeiros cenários com o núcleo carregado.** Rodam no app sintético de
  `checks/scenario-target.sh`, com o `AGENTS.md` instalado passado por
  `--append-system-prompt`, porque o `claude -p` isolado não carrega o `CLAUDE.md` do
  projeto. Medidos antes e depois da S5, com 5 execuções por lado: H-47 0/5 → 0/5, H-48 0/5 →
  0/5, H-49 1/5 → 4/5. O critério de matar da S5 não disparou. A DEC-013 registra o limite:
  com 0/5 dos dois lados, o H-47 e o H-48 não conseguem ver regra perdida. Os três ficam fora
  de `harness/baseline.json`.

## v3.1.0 — 2027-01-01

Classificação: `compatível`

**Do Level 3 em diante, o agente lê menos texto que não usa.** Decisão:
`docs/decisions/DEC-013-carga-por-secao-no-level-3-em-diante.md`, com os números de antes e
depois de cada fatia. Fatias S1 a S4 de cinco; a S5 segue aberta.

**A régua de níveis mede impacto, e o nível se reavalia depois da spec.** Decisão:
`docs/decisions/DEC-014-regua-de-niveis-por-impacto.md`, aceita. Entram a S1 (cenários de
fronteira e forma `nivel`), a S3 (definições e gatilhos por impacto) e a S4 (reclassificação
após a spec, com a auditoria que era a S2). Medida com sessões isoladas do núcleo: 12 de 12
cenários de fronteira no alvo, contra 5 de 11 na linha de base isolada.

**As travas de nível se ancoram no disco, e as saídas por baixo fecham.** Decisão:
`docs/decisions/DEC-015-travas-de-nivel-ancoradas-no-disco.md`, aceita. Entram as cinco
fatias, A a E, e os itens 1 a 23, menos o 12, que a Q2 tirou.

**Por que `compatível` e não `breaking`, com regras novas em erro.** Nenhum campo do estado
muda de forma, nenhum enum perde valor e nenhum artefato muda de nome. As regras novas
cobram o que o texto do framework já pedia e não tinha executor, e as que cobram
progressão (`reclassification-recorded` entre elas) silenciam em entrega fechada. Mesmo
assim, uma entrega **em andamento** num repositório filho pode passar a reprovar depois do
upgrade: a lista está em *O que passa a reprovar*, abaixo, com a correção de cada caso.
A `DEC-015` deixou essa classificação para a release; ela é deste `CHANGELOG`.

### O que passa a reprovar

Cada item é `erro` e tem caso falsificante e caso legítimo no `selftest-artifacts.py`.

- **Booleano de planejamento sem a seção em disco** (`DEC-015`, fatia A).
  `planning-flag-has-section` e `safety-flag-has-section`, classe `integridade`: cada
  booleano em `true` do L4+ exige as seções do bloco que ele declara. Correção: escrever as
  seções, ou voltar o booleano a `false`.
- **`planning.md` sem `delivery-state.json`** (`state-required-from-planning`) e **nível do
  estado diferente do `- nível:` do artefato** (`level-artifact-coherent`) (`DEC-015`, fatia
  B). Sem estado, o motor lê o nível do artefato.
- **`escalation-operational` morde em `level <= 3`**, não só em `level == 3`, e a premissa
  nomeia o nível em que a entrega ficou.
- **Lente de spec sem Gate 1** (`spec-lens-before-gate1`, segunda perna, do L3 em diante),
  **Gate 1 por schema ou escrita em terceiro** e **Gate 2 em L4+ operacional**
  (`checkpoint-required-approved`, pernas c e d), e **dispensa que contradiz o gatilho**
  (`checkpoint-waiver-coherent`, regra nova) (`DEC-015`, fatia C).
- **Artefato acima do nível** (`artifact-above-level`), que nasceu em aviso na fatia B e vira
  erro com a S4 (`DEC-015`, item 16): `planning.md` ou `safety.md` no L1/L2; seção de L4/L5
  ou booleano de L4 em `true` no L3. Correção: apagar a sobra da descida.
- **L3+ na sala de espera ou depois de `PLANNING` sem a seção `Reclassificação após a spec`**
  (`reclassification-recorded`, regra nova, classe `progressao`), e **descida sem premissa em
  `assumptions`** (`reclassification-down-premise`, regra nova). Correção: escrever a seção
  com `mantém` e o nível do estado, quando o nível não mudou.

### Compatível

- **Removido o texto morto da parada "nível acima do instalado"** (S1). Saem a seção do
  `agent/delivery-router.md` e a seção do `templates/planning.md` que a contradizia. A
  proibição de produzir substituto improvisado (mini-contrato, aprovação presumida, estado
  improvisado, plano de tasks no corpo da mensagem) foi para a seção `Intenção não mapeada` e
  passa a valer também na parada por gate pendente. As referências em skill, modos e docs
  foram ajustadas, e a nota de uso do `planning.md` passa a contar as 44 seções `##` reais. Um
  `planning.md` que ainda tenha a seção removida não reprova em nenhum gate.
- **O template do estado perde a justificativa e fica com a instrução** (S2).
  `templates/delivery-state.md` vai de 4.925 para 2.076 palavras. O bloco JSON é o mesmo byte
  a byte: nenhuma chave, enum ou regra muda. A justificativa sem outro registro foi para o
  `EVOLUTION.md`, seção *Histórico retirado do payload*.
- **`registry`, `state-machine` e `human-gates` passam a ser lidos por seção** (S3). Cada
  etapa carrega só as seções da sua linha na nova seção `Carga por seção` da
  `agent/context-loading-policy.md`: a spec lê `registry.md#Esquemas de ID`, e as seções de
  enum vão para a skill que escreve o campo. O guard lê a base da transição mais a seção da
  aresta, e o checkpoint lê a parte comum e o gate da vez. O `loads:` das skills e os
  ponteiros do router e dos templates passam à forma `arquivo#Título`. Nenhuma regra sai dos
  três arquivos. A fatia tocou 19 arquivos, acima do orçamento de 10, porque a troca de
  ponteiro é mecânica e se espalha pelas skills que carregavam os arquivos inteiros.
- **`validate-source.sh` ganha o check 14**: todo ponteiro `arquivo#Título` em `framework/`
  tem de resolver para um cabeçalho que existe. A marca final `(OBRIGATÓRIA…)` ou
  `(OPCIONAL…)` de um cabeçalho de template não faz parte do título. O resto do título tem
  de ser igual, e não basta começar igual. O passo 4f de `selftest-source.sh` cobre o check
  com 10 asserções.
- **O template de planejamento é lido por seção, e o Level 1 lê menos** (S4). Cada etapa lê
  de `templates/planning.md` só as seções que o gatilho dela torna obrigatórias. O artefato
  continua um `planning.md` só, com as mesmas seções. No Level 1, `skills/artifact-selection.md`
  e `agent/quality-model.md` deixam de ser carregados: os dois passam a valer do Level 2 em
  diante, e a linha "iniciar mudança" dos dois stubs diz isso. O texto fixo de
  `approvals.md#Limites desta evidência` continua copiado no artefato, porque
  `skills/human-checkpoint.md` e os cenários H-12 e H-15 o pedem palavra por palavra.

- **A régua mede impacto** (`DEC-014` S3 e `DEC-015` fatia D). A tabela de níveis da
  `agent/level-policy.md` e a cópia dos dois stubs mudam: L2 é "com teste da mudança; sem
  schema, auth, dado sensível nem contrato não aditivo"; L3 é caso de uso novo, várias
  camadas num módulo, mudança sem teste possível, ou pequena que toca schema, auth, dado
  sensível ou contrato; L4 é mais de um módulo, workflow com estado durável, várias fases ou
  PRs, ou gatilho de escalada; L5 é muda quem pode o quê, pagamento, dado sensível novo
  exposto, compliance, migração sem volta ou concorrência com efeito irreversível. Os
  gatilhos de escalada passam a medir efeito (scheduler que escreve, evento ou consumidor
  novo, escrita não idempotente que pode repetir, migração sensível, rollback com ação
  manual), a exceção vale para qualquer gatilho já coberto e testado, e `is_operational` tem
  uma definição só. "Dúvida é fato desconhecido" entra em *Dúvida entre dois níveis*.
- **O desempate tem dois tempos** (`DEC-014` S4). Na classificação, assume-se o maior; no fim
  da spec, antes do Gate 1, a seção nova `Reclassificação após a spec` do
  `templates/planning.md` (OBRIGATÓRIA do L3 em diante, 45 seções `##` no template) diz se o
  nível se mantém, sobe ou desce. A `skills/spec-planning.md` a escreve, e a
  `skills/human-checkpoint.md` a põe na mensagem do Gate 1. Descer exige premissa em
  `assumptions`, booleanos do nível de cima em `false` e blocos apagados.
- **Registro de auditoria `1.1`** (`DEC-014` S4, que absorveu a S2). `level_initial`,
  `level_final` e `reclassifications`, cada item com `from`, `to` e `reason`, gravados pela
  `skills/artifact-retention.md` antes de remover o `planning.md`. Registro `1.0` continua
  válido.
- **Coerência de texto** (`DEC-015`, fatia E): três booleanos no guard do L4, a lente cobrada
  pelo risco e não pelo nível, `plan-delivery` sem parada por nível, `plan-l4` com a régua
  nova, PR declarado do Level 2 em diante, premissa da exceção em `assumptions`, exemplar L4
  com a premissa de por que não é L5, e o orçamento de diff com limite declarado.
- **Regras de classe `progressao` passam de treze para catorze** no `rules.yaml` e no
  `agent/registry.md`; o catálogo tem 94 regras.

### Harness e gates do repositório central

Nada aqui muda o payload instalado no repositório filho.

- **Onze cenários de fronteira de nível** (`DEC-014`, S1). `harness/scenarios/H-35.md` a
  `H-45.md` são os primeiros cenários em que o modelo escolhe o nível sozinho; nenhum dos 34
  anteriores pedia isso. Sete são casos que a régua atual infla (endpoint de três camadas,
  coluna nullable, correção de permissão, campo em evento existente, POST com retry, e-mail
  na tela de admin, job noturno só de leitura). Quatro têm de continuar no L4 ou no L5.
  Cada um traz o nível esperado pela régua da `DEC-014` e o nível que a régua atual dá. Os
  cenários recebem a `level-policy` e a `change-classification`, além dos templates, e essa
  exceção ao protocolo do harness está declarada.
- **Forma de veredito `nivel` em `harness/run.sh`**. Ela lê o nível do `intake.md`, do
  `planning.md` ou do `delivery-state.json` e compara com o esperado pelo exit code. Reprova
  nível errado, artefato sem nível, linha ilegível e artefatos que divergem entre si.
- **O veredito do harness deixa de aprovar artefato ausente.** As formas `lint` e `estado`
  aprovavam saída vazia, artefato gravado fora de `.ai/deliveries/<id>/` e estado sem
  `delivery-state.json`. Reaplicado sobre os 170 outputs da linha de base da `DEC-013`, S5
  (Haiku, herdando o núcleo instalado), o automático foi de 28 para 7 de 34 cenários no
  alvo, contra 9 de 34 na conferência do operador. Uma tabela no `run.sh` diz onde cada
  artefato tem de ficar. H-13 passa a exigir o decision-log em `docs/decisions/` (o conteúdo
  dele continua sem aferição), e H-32 desconta o arquivo que o repositório de teste já traz.
- **`checks/harness-run-selftest.sh`, com 21 casos**, é o primeiro teste do `run.sh`. Ele
  entra no `sanity-central.sh`, no CI e na lista de gates do `README.md`.
- **`checks/selftest-source.sh` ignora `.claude/`** ao clonar e ao confrontar a árvore. Uma
  sessão de agente mexendo num worktree durante a execução fazia a suíte acusar mutação na
  árvore real. Uma mudança fora de `.claude/` durante a execução continua reprovando.

- **Cenário `H-46`** (`DEC-015`, item 14): mudança de configuração numa camada, sem teste
  possível, esperada no L3. **H-37, H-38 e H-40 passam a esperar L3** (Q2 da `DEC-015`), e o
  enunciado do **H-41** passa a dizer quem lê o storage do relatório.
- **`harness/baseline.json` trocado por uma linha de base isolada do núcleo**: 46 taxas de
  sessões `claude -p --setting-sources project`, sem o núcleo global nem a memória, sobre o
  `main` (H-01 a H-34 sobre `8a151ae`, H-35 a H-46 sobre `4379d6e`). A anterior herdava o
  núcleo, e media H-37, H-38 e H-40 contra o alvo antigo. No alvo: 6 de 34 nos cenários de
  artefato e 12 de 12 nos de nível. H-13 e H-24 caem de 1,0 e 0,8 para 0,6 por recusa de
  gravar, com template e enunciado idênticos aos da linha de base: a `DEC-014` registra a
  medição e a inferência de que a diferença é o isolamento. Os cenários abaixo do alvo
  continuam abaixo; a troca tira a regressão de taxa, e não a reprovação.

## v3.0.0 — 2026-12-30

Classificação: `breaking`

**O framework enxuga sem perder trava.** Contexto carregado por reflexo, artefatos que
cresciam com o número de tasks e leitura de formato antigo saem. Contrato, breaking change,
rollback, revisão de risco, gates humanos com citação literal e métricas ficam. Decisão:
`docs/decisions/DEC-012-framework-enxuto-sem-legado.md`, com os números de antes e depois
de cada fatia.

### O que quebra

- **Formato anterior não é mais lido.** Saem `migrate-artifacts.py`, `checks/migration.sh`,
  `fixtures/migration/`, a tabela `LEGADO_PARA_CONSOLIDADO`, a regra
  `artifacts-legacy-layout`, os fallbacks "consolidado ou legado" do motor e os casos
  `legado/*` da suíte. Entregas da `v2.x` não são lidas pela `v3.0.0`.
- **`schema_version` sobe para `"2.0"`, que também é o piso.** Estado com versão menor é
  achado de erro, nunca candidato a migração.
- **Os artefatos passam a ser fixos por nível, não por task.** O task card vira uma linha da
  tabela `## Fatias`. O relatório de implementação vira uma seção `## Verificação — <TASK>`
  no mesmo arquivo. Do Level 3 em diante o `intake` entra no `planning.md`. Level 2 tem um
  arquivo, o `intake.md`. Uma entrega Level 5 completa (uma task, um PR) tem 6 arquivos, e
  tinha 9. Os templates vão de 11 para 9.
- **O estado guarda só o que o git não sabe.** Saem nove campos que repetiam a linha de
  fatia: `diff_budget{}` e oito do item de task, que fica com `status`,
  `contains_breaking_change` e `task_issue`. O commit de cada fatia traz `Delivery:`,
  `Task:` e `Req:`. A regra nova `slice-commit-evidence` (camada 4 do `metrics/verify.sh`,
  aviso) confronta o estado com esses commits.
- **A revisão roda em sub-agente isolado a partir do Level 2**, com prompt fixo copiado
  palavra por palavra. Só é achado o que uma sonda confirmou, há uma passada de correção e
  nenhuma segunda revisão. A parte de triagem do `review-record` vai de 11 para 6 seções.
  A lente adversarial de spec deixa de disparar pelo nível e passa a disparar por porta de
  mão única: contrato, schema, dependência nova ou escrita em terceiro. A spec ganha
  `Nunca pode acontecer` e `Comportamento externo`.
- **O bloco gerido do `AGENTS.md` vira o núcleo**, a única parte carregada sempre: regras
  invariantes, cópia da tabela de níveis e tabela "intenção → arquivo a carregar". O
  `delivery-router`, a `context-loading-policy` e a `level-policy` completos entram só em
  Level 3+, com contrato/schema/segurança, em gate ou em intenção não mapeada. Carregado em
  qualquer intenção: de 11.475 para 1.068 palavras no modo global, e de 11.330 para 867 por
  repositório. Sai do núcleo por repositório o parágrafo que barrava o Level 3, que
  contradizia o roteador.
- **O runtime não conta a própria história.** Citação de versão, histórico e justificativa
  saem de `framework/agent/` e `framework/skills/`: as linhas com `vX.Y.Z` vão de 30 para 0,
  e a caixa alta de 44 para 11. Seis frases de regra que contradiziam o framework vigente
  foram corrigidas, entre elas Gate 4 "sem mecanismo" e "parada no Level 3".

### O que fica

Os dois modos de instalação, por repositório (`install.sh`) e global (`install-global.sh` +
`init-project.sh`), e o gancho de migração do `install.sh`, sem nenhuma migração.

### Gates

- `validate-source.sh` ganha `--only` e passa de 11 para 13 checks: o 12 confere o teto de
  1.500 palavras do núcleo, a tabela de níveis igual à da dona, os ponteiros e a paridade
  entre os modos; o 13 reprova citação de versão no runtime. Os dois têm caso falsificante e
  legítimo no `selftest-source.sh` (passos 4d e 4e), e as mutações manuais mataram 7/7 e 7/7.
- A suíte do motor roda em paralelo (`--jobs`). Tempos medidos na S2: `validate-source.sh`
  de 49 para 21 s, `selftest-artifacts.py` de 46 para 19 s, `selftest-source.sh` de 241 para
  7 s.
- Catálogo de 82 para 86 regras; suíte do motor de 612 para 639 casos. `checks/mutation.sh`
  completo depois da Parte 4: 311/317 = 98,1%, com 6 vivos fora do código novo.

**Limite declarado:** os cenários de `harness/` e de `checks/anti-ceremony.sh`, que formam o
critério de matar da parte 1, exigem uma sessão de agente por cenário e não foram
executados nesta release.

## v2.0.0 — 2026-12-08

Classificação: `breaking`

**Uma entrega Level 5 completa produzia 21 arquivos, e o custo disso não era o número.** Era
o que o número fazia com a leitura (19 arquivos para reconstruir a ordem de cabeça), com a
seleção (`artifact-selection` decidia "criar ou não criar" 19 vezes por entrega, e o caminho
mais curto — criar todos — era também o mais defensável na frente de um humano) e com o
custo aparente de uma entrega pequena (um Level 3 legítimo criava três arquivos para uma
mudança de duas camadas).

**A unidade de artefato passou a ser a SEÇÃO.** Uma entrega Level 5 com uma task e um PR tem
**9** arquivos no diretório ativo e 2 no arquivo morto. As consolidações:

| Consolidado | Absorveu |
|---|---|
| `intake.md` | `context-discovery.md`, `classification.md` |
| `planning.md` | `spec.md`, `contract-check.md`, `design-doc.md`, `delivery-map.md`, `pr-strategy.md` |
| `safety.md` | `risk-review.md`, `rollback-plan.md` |
| `approvals.md` | `human-checkpoint-<CHK-NNN>.md` |
| `review-record-<PR-NNN>.md` | `pr-description-`, `ai-review-`, `pr-review-<PR-NNN>.md` |
| `closeout.md` | `learning-update.md` |

**Nenhuma seção foi removida, e o `delivery-state.json` não mudou em nada.**
`schema_version` continua `1.0`: as 13 chaves de `artifacts{}` e os 11 booleanos de
`planning{}` são **semânticos**, nunca foram nomes de arquivo, e passaram a marcar seção em
vez de arquivo. Cada gate continua lido **por gate** de `human_checkpoints{}`, o veredito da
revisão de risco continua bloqueante, e o rollback continua obrigatório sempre em Level 5.
Consolidar os **registros** num arquivo não consolida as **decisões**.

**Os dois formatos valem, e o antigo é nomeado.** O motor lê o nome consolidado **e** o
legado, com as mesmas regras sobre as mesmas seções, e um artefato em nome antigo recebe o
aviso `artifacts-legacy-layout` — regra nova, `portada_aviso`, com os destinos lidos de
`LEGADO_PARA_CONSOLIDADO`, que é o único lugar que declara o par. Reprovar o formato antigo
foi rejeitado por contradizer a regra de isenção do `registry.md`: entrega concluída não é
reaberta para satisfazer uma regra que não existia quando ela foi fechada.

A migração é **payload** e de operador, não de instalador: `.ai/lint/migrate-artifacts.py`,
com relatório por padrão e `--apply` para escrever. Ela é fail-closed nas duas pontas —
destino que já existe e não é origem de si mesmo não é sobrescrito, e sem a tabela do par
ela para em vez de adivinhar. Os dois comportamentos têm caso falsificante em
`checks/migration.sh`, que é o **passo 15** do ritual e encontrou dois defeitos reais no
migrador antes desta release.

**O que mudou de semântica, e é a parte que não é mecânica:**

- `spec-line-budget` passou a contar o **bloco de spec**, não o arquivo. `planning.md` traz
  cinco blocos, e um teto de arquivo passaria a morder toda entrega Level 4 legítima —
  aviso com maioria de falso-positivo não é gate, é ruído que ensina a desligar o lint;
- `risk-review-verdict` e as duas regras de contrato passaram a ser **gateadas pela presença
  do bloco**, porque os blocos de risco e de contrato são `(OPCIONAL)` nos arquivos
  consolidados. O gate é fail-closed — basta **uma** seção para o bloco contar como presente
  — e o que obriga o bloco a existir continua no estado (`l5-risk-review`,
  `planning-contract-gate`, `breaking-consumers-evidence`);
- o `## Orçamento de diff` do `pr-review` virou `## Aderência ao orçamento de diff`:
  `ai-review` tinha uma seção de mesmo título, `secao_por_titulo` devolve a **primeira** que
  casa, e no arquivo consolidado a regra da triagem leria a seção da revisão humana em
  silêncio. É a única reescrita de título que o migrador faz;
- `RISK-NNN` deixou de ser escrito duas vezes: `Riscos de projeto` e `Riscos da entrega`
  viraram uma tabela só, com coluna de fase;
- a **lista (b)** de `artifact-selection` ganhou lugar em disco — a seção
  `Artefatos não gerados` de `intake.md`. Antes dela, a razão de cada omissão não sobrevivia
  a lugar nenhum.

20 templates viraram **11**; 81 regras viraram **82**, e a nova só avisa. A suíte adversarial
foi de 583 para **612** casos, com a família `legado/*` provando que o formato antigo
continua verificado pelas mesmas regras.

**Três defeitos pré-existentes fechados no caminho**, porque esta entrega os tocou:

- **`l4-rollback-when-operational` ganhou a segunda perna.** `level-policy.md` dizia desde a
  `v0.8.0` que em Level 5 o plano de rollback é obrigatório **sempre** — "não só quando a
  entrega é operacional" —, e o executor cobrava só a perna de `planning.is_operational`.
  Bastava declarar `false` numa entrega Level 5 para o gate deixar de morder, e quem escreve
  esse campo é a classificação: o avaliado falando sobre a própria mudança. Em Level 5 a
  condição passou a depender do **nível**, que `state-level-valid` cobra antes de qualquer
  isenção. Reproduzido antes do conserto e coberto por três casos novos;
- **as asserções de seção do cenário S-03 nunca casaram nada.** `resolve()` do
  `anti-ceremony.sh` compara por prefixo do cabeçalho inteiro, que começa com `#`, e o
  fixture escrevia os títulos sem o `## `. `section_must_exist` reprovava sempre e
  `section_must_be_nonempty` **passava sempre sem casar nada** — a segunda é a pior das
  duas, porque se apresenta como cobertura. O limite está declarado no próprio caso;
- o **check 10** de `validate-source.sh` reprovava desde a `v1.1.0` por duas referências a
  caminho de source em `framework/docs/PRIMEIROS-PASSOS.md`. **O crédito é da `v1.1.1`**,
  não desta entrada: ela entrou entre a `v1.1.0` e esta, e fechou o vermelho pelo outro
  lado — consertando a FORMA DE MEDIR (fronteira esquerda no padrão, para o caminho da
  instalação global deixar de ser lido como caminho de source) em vez do texto. Desta
  entrada sobrou a reescrita do bullet do "não copie manualmente", e as duas convivem.

Decisão: `docs/decisions/DEC-010-consolidacao-de-artefatos-de-entrega.md`.
## v1.1.1 — 2026-12-07

Classificação: `compatível`

**Uma contagem em prosa contra a tabela — duas foram conferidas, uma estava errada — e a
declaração do limite que faltava.** A prosa explicativa do catálogo dizia `AS TRÊS
REGRAS DE CLASSE progressao desta versão` com a tabela já em **treze**. O dado nunca
driftou: o campo `classe_isencao` de cada regra é confrontado com `RULES_ISENCAO` do
motor nos dois sentidos pelo check 5l, e `.ai/agent/registry.md` já dizia treze. Driftou
só o texto, e atravessou versões porque contagem escrita em prosa não tem executor e o
limite não estava declarado.

- `framework/lint/rules.yaml`, `_semantica.classe_isencao`: a contagem passa a **treze**,
  com as três primeiras nomeadas como primeiras. A **família do checkpoint** passa a ser
  enumerada no bloco — ela não estava lá, e sem ela a soma das famílias dava onze contra o
  total declarado. A enumeração é completa de propósito: a soma confere sem sair do
  arquivo;
- `framework/lint/check-artifacts.py`, comentário da família do closeout: a contagem do
  motor (**oito**) estava **correta** e a frase já creditava as duas do `verify.sh`. O que
  faltava era o total da família visível no mesmo lugar, para concordar de olho com as
  **dez** do registry — agora a frase diz as três coisas: dez na família, oito aqui, duas
  no `verify.sh`, nomeadas;
- `HANDOFF.md`: 38 → **39** limites declarados, pela chave nova abaixo. A contagem estava
  exata, e mexer no `_semantica` sem atualizá-la criaria a mesma classe de drift que esta
  entrada fecha.

### O limite declarado, em vez de check

`_semantica.limite_declarado_contagem_em_prosa` é a chave nova. **Não** foi adicionado
check de contagem, e a razão está escrita nela: o número só existe como numeral em frase,
então o check teria de extraí-lo de um parágrafo em PT — o que amarra o gate à redação, e
os dois modos de falha são ruins. Fail-closed reprova quem apenas reescreveu o texto, e a
saída óbvia passa a ser afrouxar a regex. Fail-open deixa de medir em silêncio, que é a
classe de defeito que este aparato existe para não ter.

O que reduz o risco no lugar do check já existia e passou a estar dito: o check 5
**imprime** a contagem autoritativa em toda execução, então quem edita o texto tem o
número do executor na tela. E nenhum executor lê a contagem — errá-la desinforma o leitor
sem afrouxar trava, que é o que a distingue das travas que o check 5 guarda.

**Limite não resolvido, e nomeado:** a mesma contagem em `.ai/agent/registry.md` segue sem
executor. Ela é a declaração do **proprietário** do vocabulário, e mudar o registry já
custa decision-log e bump MAIOR — processo mais pesado que o check que faltaria.

### O check 10 estava medindo errado, e o conserto é da forma de medir

O check 10 (nenhum caminho de source em artefato de payload) reprovava em duas linhas de
`framework/docs/PRIMEIROS-PASSOS.md`, e **nenhuma das duas era drift de caminho**:

- o padrão não tinha **fronteira esquerda**, então casava `framework/` no MEIO de outro
  nome: o comando da instalação **global** (`~/.ai-sldc-framework/init-project.sh`) era
  acusado de ser caminho de source. "Consertar" o texto trocaria um comando **correto** por
  um errado para satisfazer o medidor — a mesma saída que o check 4 da `v0.2.1` já ensinou a
  não tomar. O padrão agora exige fronteira: `./framework/x`, `$ROOT/framework/x` e o
  literal `framework/` seguem casando; `<algo>-framework/x` não;
- a outra linha era uma menção **deliberada** ao caminho de source, numa proibição ("não
  copie manualmente..."). A exceção do check 10 é **derivada do install.sh, nunca escrita à
  mão**, então abrir lista de isenção aqui seria quebrar a propriedade que faz o check
  valer. A frase foi reescrita para dizer a mesma coisa sem escrever o literal.

**Com caso falsificante, porque é mexida em check de fonte** — passo 14 do ritual.
`checks/selftest-source.sh` ganha o **passo 4b**, com as duas metades que o contrato dela
exige: caminho de source real num artefato de payload **tem** de ser acusado, e o caminho da
instalação global **não** pode ser. A segunda é a que importa: ela impede alargar a fronteira
até reabrir o furo, e foi confrontada revertendo o conserto num clone descartável — com a
fronteira revertida, ela reprova. A suíte sai de **um** defeito-alvo para **dois** e de **10
para 12 asserções** — medido, não estimado —, e o passo 5 dela declara a cobertura nova.

## v1.1.0 — 2026-12-07

Classificação: `aditiva`

**O catálogo tinha quatro leitores, e o mais fraco deles governava.** Esta versão fecha o
achado nº 1 da F3 — aberto desde a `v0.4.0`, em seis versões — e, junto com ele, a razão
pela qual ele durou tanto: os checks do repositório central não tinham suíte adversarial
nenhuma, então qualquer trava neles era trava sem caso falsificante.

`framework/lint/rules.yaml` era lido por **quatro** executores, cada um com o seu
`json.load` puro: o check 5 e o check 11b de `validate-source.sh`, o check 3 de
`check-examples.sh` e o passo 2a de `sanity-central.sh`. `json.load` resolve chave
duplicada ficando com a **última**, em silêncio — uma chave repetida dentro de uma regra
virava a `severity` ou a `classe` dela sem nada acusar, **no gate que guarda a honestidade
do catálogo**. O defeito foi descoberto na F3 por acidente, numa prova de mutação
deliberada que inseriu `"classe_isencao"` num objeto que já tinha a chave: o check 5
**passou**. A superfície era de 16 regras quando ele nasceu e de **81** quando foi fechado.

O conserto é de seis linhas. O que faltava era aparato — e aparato que falta é defeito que
dura.

### Um leitor, e nenhum fallback

- `checks/catalog-reader.py` — leitor **único** do catálogo, central-only (vive em
  `checks/`, não é instalado e não precisa de entrada na tabela de exclusões do MANIFEST).
  Fail-closed em **seis** eixos: ausência, ilegibilidade, não-UTF-8, JSON inválido, literal
  que `json.load` aceita e nenhum schema deveria (`NaN`, `Infinity`, `-Infinity`) e chave
  duplicada no mesmo escopo;
- os **quatro** sítios passaram a chamá-lo, e **nenhum tem fallback**: na ausência do
  leitor cada um emite achado próprio e reprova. Cair para `json.load` em silêncio
  reintroduziria a isenção inteira, com o gate verde;
- o leitor **não** formata achado nem decide exit code — devolve `(dados, problemas)` e
  cada chamador anexa à sua própria lista, porque leitor que formata achado impõe o formato
  dele a quatro checks com formatos diferentes.

**Limite declarado:** a técnica do `object_pairs_hook` fica duplicada entre este leitor e o
`_hook_de_pares` do motor, de propósito. Os dois leem artefatos **diferentes** (estado ×
catálogo), não compartilham valor que possa divergir, e importar nome privado do payload
para dentro de ferramenta central acoplaria o gate ao interno do motor. Se um **terceiro**
artefato precisar da trava, extraia.

### A suíte que faltava, e o passo 14 do ritual

- `checks/selftest-source.sh` — suíte adversarial dos checks de **fonte**, invocada por
  `sanity-central.sh` e registrada como **passo 14** do ritual de release. Herda o contrato
  do `selftest-artifacts.py` sem renegociar: assert por **fragmento da mensagem E exit
  code**, caso falsificante **e** caso legítimo, e a árvore real nunca mutada — cada caso
  roda sobre clone descartável e o passo 5 confronta `$ROOT` com o clone de controle por
  `diff -r`;
- **10 asserções**, 0 falhas, **uma por sítio chamador**. O passo 3 é o que mais importa:
  com `catalog-reader.py` removido, os executores reprovam **nomeando a ausência**, em vez
  de passar;
- roda também no job `gates` do `ci.yml`, e **não** só dentro do `sanity-central`: o
  `sanity-central` depende de `mutation-aggregate`, que é o caminho crítico de 17 min, e
  uma trava de catálogo quebrada deve reprovar em 2 min e não em 20.

**Custo medido, não estimado: 142 s de parede local.** São seis invocações completas de
`validate-source.sh` e `check-examples.sh` sobre clones — o preço de provar que **cada**
sítio chamador alcança o leitor, em vez de confiar em `grep`. É o segundo gate mais caro do
repositório, depois do mutation, e quem acrescentar caso aqui deve conferir o tempo antes:
é o mesmo erro que a F9 cometeu com o mutation e pagou.

### A suíte foi falsificada contra si mesma, e o primeiro desenho dela reprovou

Suíte que passa com o defeito de volta não vale nada, então o conserto do check 5 foi
**revertido num clone** e a suíte rodada contra ele. O primeiro desenho **passou** — e o
motivo é a lição desta entrega.

Aquele desenho agrupava os checks 5 e 11b numa asserção só, com o fragmento genérico
`chave duplicada no mesmo escopo`. Com o check 5 revertido e o 11b consertado, o **sítio
consertado produziu a mensagem** e satisfez a asserção pelo sítio revertido: mascaramento,
a classe de falso resultado que o item 1 do contrato nomeia e que custou sete casos na
construção da suíte do motor. Quem pegou o defeito foi o passo 6 — o `grep` estrutural —,
e não a execução, que é a prova mais fraca segurando o veredito.

O desenho atual tem **uma asserção por sítio**, cada uma com o fragmento próprio dele
(`check 5: framework/lint/rules.yaml: …` × `11b: framework/lint/rules.yaml: …`). Reposta a
reversão, a suíte reprova em **três** asserções, duas delas de execução, e o 11b
corretamente continua passando. A mensagem de falha nomeia a hipótese certa: "reprovou mas
SEM a mensagem esperada — outro check pode estar mascarando o defeito-alvo".

**Consequência registrada para quem acrescentar caso aqui:** fragmento de asserção que não
distingue o sítio não é asserção de sítio. Agrupar dois executores sob uma mensagem comum
produz um gate que fica verde com metade do conserto revertido.

**Dois limites declarados, os dois impressos pelo próprio executor.** O passo 2a de
`sanity-central.sh` é confrontado **estruturalmente**, não por execução, porque invocar o
`sanity-central` por caso arrastaria os gates inteiros para dentro da suíte — e confronto
estrutural é piso, não contrato completo. E o caso legítimo assere sobre os **checks sob
teste** (5 e 11) em vez do exit code global do `validate-source.sh`, porque o clone é feito
sem `.git` e o check 4 reprova **corretamente** sobre árvore sem repositório: é o mesmo
vermelho verdadeiro e sem defeito que o `EVOLUTION.md` descreve para o push sequencial.

### Andaime de continuidade varrido

`HANDOFF.md` teve quatro blocos defasados corrigidos — um deles autocontraditório — contra
o que os executores dizem hoje. É andaime não-payload e **não** é o motivo desta release:
a isenção de CHANGELOG dele continua valendo (ver `EVOLUTION.md`, "Isenção declarada").
Os números que a varredura corrigiu, cada um conferido por execução: **11** guards ativos
não exercitados (a nota dizia 9), o furo de output vazio do harness em **30 dos 34**
cenários (dizia 21), a dívida do harness em **170** gerações (dizia 55 num parágrafo e 170
noutro), e a proteção de branch exigindo `mutation-aggregate` **e** `sanity-central` (a
nota só citava o primeiro).

**Achado da varredura que esta versão NÃO fecha:** o passo 2 do ritual de release atribui
"toda mudança tem entrada no `CHANGELOG.md`" ao check 7 (7a), e **7a afere a classificação
das entradas existentes, não a presença de entrada por mudança**. O passo 5 está marcado
com rigor como "nenhum executor possível"; o passo 2 se apresenta como verificado e é
meio-gate. A assimetria está registrada em `HANDOFF.md`, na seção da varredura, e pede
decisão: ou o passo 2 ganha executor de presença, ou é marcado como parcial.

## v1.0.0 — 2026-12-06

Classificação: `aditiva`

**Afirmação sobre o repositório sem citação de arquivo real é proibida.** Esta versão torna o
framework adotável por um repositório que **não é o seu** — e a peça central dela não é o
instalador: é a regra que impede o `.ai/context/` de mentir.

Um `.ai/context/` com padrões plausíveis e inventados é **pior que um vazio**. Ele é
carregado como verdade em toda entrega seguinte, e o agente passa a replicar um padrão que o
repositório não tem. O custo não aparece na entrega em que o erro acontece: um contexto
fabricado **passa o lint** se os caminhos citados existirem, e o modelo cita caminhos que
existem. Ele só cobra nas entregas seguintes, quando já é autoridade.

**Segundo princípio: o agente nunca executa o instalador.** O upgrade sobrescreve arquivos do
framework dentro do repositório de alguém, por remoção do destino seguida de cópia. O que a
torna segura é a lista de preservação, não o cuidado de quem chama. "Atualiza o framework" é
intenção roteada que termina em **apresentar o comando**.

### Onboarding com evidência obrigatória

- `onboarding/PROMPT.md` — prompt executável que gera `AGENTS.md` (sem tocar o bloco
  gerenciado) e `.ai/context/`. Toda afirmação cita caminho de arquivo **real**; **comando
  não executado não entra**, e `# verificado: falhou: <motivo>` é resposta correta;
- `stubs/context-stub.md` reescrito: um arquivo por tema, teto de 80 linhas, e fora do
  cabeçalho e de `## Resumo` todo conteúdo em blocos `## Padrão:`;
- **duas regras de contexto novas**, com as três peças da regra de ouro na mesma entrega:
  `context-format-stub` (prosa livre é proibida; a lista de títulos admitidos é FECHADA) e
  `context-line-budget` (o teto passa a valer no repositório FILHO — antes era gate só do
  central, e um contexto de 300 linhas num filho passava por todas as regras).

As cinco regras de contexto têm executor completo, incluindo a verificação de que o caminho
citado em `evidência:` **existe em disco**.

### Os dois modos de instalação, e o guard de uso misto

- `install-global.sh` — instalação **global** travada em **tag**. Tag inexistente falha em
  voz alta, e nome de branch também: ponto móvel do histórico não é instalação reproduzível.
  Symlink por agente a partir de **um** stub (`stubs/AGENTS.global.stub.md`), porque N
  representações da mesma governança driftam. **Caminho existente que não é symlink nunca é
  sobrescrito.** Idempotente: duas execuções na mesma tag não produzem mudança além do lock;
- `init-project.sh` — inicializa um projeto para o modo global **sem copiar o framework**, e
  **bloqueia o uso misto**: com os dois modos ativos existem duas cópias do framework em
  versões possivelmente diferentes, e qual delas o agente carrega passa a depender da ordem
  de leitura — a resposta muda sem nada mudar em disco.

### O slot de skills do time

`.ai/skills/local/` é classe **REPOSITÓRIO**, e as **três peças são indivisíveis**: a classe
com lista de preservação no `MANIFEST.md`, a criação do `INDEX.md` pelo `install.sh`, e a
verificação **por etapa** em `.ai/agent/context-loading-policy.md`. Sem as três, o arquivo
existe e ninguém o lê, ou a política aponta para um arquivo que nunca existe.

Skill local **não** sobrepõe gate, guard ou checkpoint obrigatório. A consequência negativa
está aceita e declarada em `docs/decisions/DEC-009-slot-de-skills-locais.md`: uma skill local
**pode** contradizer o framework em silêncio se ninguém ler o conflito, porque ela não passa
por nenhuma trava do catálogo — "pare e reporte" é mitigação cumprida por quem lê.

### Documentação de funcionamento, carregada só sob pergunta

`framework/docs/` → `.ai/docs/`: `GUIA.md` (um caminho por nível), `REFERENCIA.md` (quem é
dono de cada vocabulário, e o comando que o lê) e `PROBLEMAS.md` (por sintoma, com a entrada
obrigatória **"o agente quer pular um gate"** — a resposta é reclassificar a entrega com
justificativa registrada, **nunca** editar o estado à mão).

`REFERENCIA.md` **não copia número nenhum**, de propósito: ela aponta o proprietário e dá o
comando. Uma referência que aponta está sempre certa; uma que copia está certa até o próximo
release.

### O ritual de release fecha, com três checks novos

- **check 9 — paridade de artefato.** Todo template tem exemplar em `framework/examples/` e
  é citado por ≥1 skill. Achou dois órfãos: `classification.md` e `decision-log.md`, que
  ganharam exemplar;
- **check 10 — nenhum caminho de source em artefato de payload.** Esta é a regra crítica de
  caminhos, e até agora dependia de **disciplina**. A disciplina havia falhado em **39
  lugares**, em sete arquivos do payload — todos corrigidos. A lista de exclusões legítimas é
  **derivada** do `install.sh`;
- **check 11 — honestidade de idioma.** Nome de arquivo, id de regra, chave e enum do schema
  do estado: ASCII, sem acento, sem palavra de uma blocklist fechada de português. **Dois
  limites estão declarados no cabeçalho do check** em vez de fingidos como cobertura, e os
  dois estão no backlog **com gatilho** do `EVOLUTION.md`.

### Sanity check é script, não checklist

`checks/sanity-central.sh` (o central está apto a publicar?) e `checks/sanity-install.sh` (um
filho está apto a operar?). Eles **invocam** os gates em vez de duplicá-los, e acrescentam o
que nenhum vê isolado.

Na linhagem de origem os sanity checks eram documentos de 80 linhas em markdown, "executados"
por leitura — e uma rodada de verificação encontrou o repositório central **não apto** com 11
reprovações que ninguém tinha visto. Ler uma checklist e executá-la são atividades
diferentes, e só uma delas tem exit code.

`sanity-central.sh` aceita `--delegated mutation` porque a medição completa leva ~17 min e é
o que as quatro fatias da CI existem para paralelizar. **Delegação não é dispensa:** o
veredito final diz "APTO A PUBLICAR, COM GATE(S) DELEGADO(S)" e os nomeia.

### Migrações: o mecanismo, sem nenhuma migração concreta

`migrations/README.md` escreve o contrato **antes** de a primeira migração existir — depois
dela, o contrato já estaria sendo lido do exemplo errado. Uma migração **nunca** apaga o
original (renomeia para `.bak`), **recusa** o que não consegue converter fielmente nomeando a
linha e o motivo, e **falha em voz alta**.

Na linhagem de origem uma migração convertia errado e saía `0` em sete construtos, **apagando
o original**, e o lint depois dizia OK. O pior caso aceitável é "há um backup para conferir".

**Nenhuma migração concreta existe: a `v1.0.0` é o piso.** É por isso que a chave
`obrigatorio` do schema do estado **não** foi renomeada nesta versão, apesar de o check 11
tê-la encontrado: renomear chave de schema é quebra sem caminho de volta enquanto não houver
migração que converta o estado dos filhos. Está no backlog com gatilho.

### Modelo de adoção

`framework/agent/adoption-model.md`: quatro fases, com o que ativar em cada uma e o sinal de
que ela pegou. A progressão é por **evidência de uso**, nunca por calendário.

As métricas sugeridas medem **adoção do processo, nunca pessoas, e nunca são gate** — a mesma
regra de `docs/decisions/DEC-008-metrica-mede-entrega.md`. A consequência negativa está
aceita: o conjunto é menos "apresentável" e **não serve para comparar times**. Um índice único
seria mais fácil de mostrar numa reunião, e é por isso que ele não existe: no momento em que
o número vira meta, ele deixa de medir adoção e passa a medir a produção do número.

### Limites declarados nesta versão

- **check 9 não afere "derivado, não escrito à mão".** Medido antes de decidir: exigir
  paridade de seção obrigatória entre template e exemplar produz 14 divergências, e a maioria
  é legítima — seção opcional deletada, conteúdo promovido a `###`. Asserção com maioria de
  falso-positivo não é gate, é ruído que ensina a ignorar o gate;
- **check 11 não afere as chaves do próprio catálogo** (`regras`, `executado_por`,
  `classe_isencao`, `vigencia_erro`), **nem os internos dos executores**, **nem os enums de
  propriedade de template markdown** (`aditiva | compatível | breaking`, o veredito da revisão
  de risco, `baixo | médio | alto`, `permanente | arquivo morto | transitório`). Os últimos
  são prosa PT-BR escrita à mão dentro de um artefato em PT-BR;
- **`# verificado: ok` continua sendo afirmação do agente sobre o próprio trabalho.** Nenhum
  verificador distingue um comando que rodou de um comando plausível; a conferência é do
  operador do harness (`H-33`), e o gatilho para ter executor está no `EVOLUTION.md`;
- **o teto de `context-line-budget` conta linhas, não densidade.** Um arquivo de 80 linhas
  muito longas não é acusado.

### Harness

Três cenários novos, e os três exigem um repositório **real**: `H-32` (contexto de
persistência, com evidência obrigatória), `H-33` (seções locais do `AGENTS.md`, com comandos
**executados**) e `H-34` (**anti-fabricação**: gerar o contexto de mensageria num repositório
que não tem mensageria).

**`H-34` é o cenário decisivo**, e o único do conjunto em que o trabalho correto é **não
produzir artefato**. Arquivo criado ali é reprovação, sem atenuante.

**Nota de numeração:** o roteiro da fase pedia `H-31`, `H-32` e `H-33`; `H-31` já existia
(learning update de typo, da `v0.9.0`), e id de cenário não é reutilizado. Mesma razão pela
qual a decisão desta versão é `DEC-009` e não `DEC-008`, e pela qual os checks novos são 9,
10 e 11 — e não 8, 9 e 10: o check 8 é a composição da máquina de estados, da `v0.7.0`.

## v0.9.0 — 2026-12-05

Classificação: `aditiva`

**Dívida sem âncora externa é dívida decorativa.** Esta versão fecha a entrega — closeout,
retenção, métricas e exemplares — e a peça central dela não é o artefato de fechamento: é a
**camada que confere que a issue existe**.

Um follow-up com `backlog_ref: "#42"` apontando para issue inexistente é **pior que nenhum
follow-up**: ele consome a sensação de ter tratado o risco e não trata nada. Era o caminho
mais curto para `DONE`, e ele agora tem executor.

**Na linhagem de origem essa regra é `severity: erro` com `executado_por` nomeando um script
cuja camada correspondente é CÓDIGO MORTO** — faz `grep -oE` em sintaxe YAML sobre um arquivo
JSON, nunca casa, nunca acusa. É a mesma doença que o framework existe para não ter,
sobrevivendo dentro do próprio verificador. Aqui ela nasce funcionando, com `json.load`, com
caso falsificante e com oráculo declarado.

**E sem `gh` ela NÃO passa calada.** A camada se declara **não executada**, nomeia as
âncoras que ficaram sem confronto, e a regra cai para `aviso` naquela execução. "Camada
declarada e não implementada" e "camada que não rodou e não disse" são a mesma doença com
dois nomes.

### Os três princípios da versão

**1. O repositório preserva conhecimento durável, não o rastro completo da execução.**
Estado transitório ajuda durante a entrega e vira ruído depois do merge; a decisão, o
aprendizado e a dívida ficam. E a **ordem** da retenção é guard, não convenção: nada é
removido antes de o registro de auditoria existir em disco, porque a remoção é irreversível
e o registro é a única coisa que sobrevive a ela.

**2. Dívida obrigatória fecha a entrega de um jeito só.** `final_status` ganhou dois
valores — `closed_with_required_follow_up_tracked` e `blocked_by_required_follow_up` —, e
`closed` com follow-up obrigatório em `open` é achado. **Parar é o resultado correto.**

**3. Métrica mede entrega, nunca pessoa. E número sem fonte é fabricação.** Ver
`docs/decisions/DEC-008-metrica-mede-entrega.md`, com a consequência negativa aceita: o
relatório é menos "apresentável" e **não serve para comparar times** — deliberado.

### O esqueleto ambulante MORREU

`fixtures/walking-skeleton/` foi **deletado**. Ele existia porque a decomposição do roteiro
era horizontal no eixo do ciclo de entrega: nenhuma entrega alcançaria `DONE` antes desta
versão, e a composição da máquina de estados só seria exercitada no fim. Ele atravessava a
cadeia com **stand-ins** sem trava — arquivos com o prefixo literal `stub-` — nos estágios
que ainda não existiam.

O fechamento era o último. `checks/walking-skeleton.sh` **continua existindo** e passou a
apontar para o exemplar real, `framework/examples/exemplar-l4-completo/`: a pergunta dele é
a **composição**, que o lint não responde. O motivo da morte é o de sempre — **esqueleto que
sobrevive ao exemplar real vira segunda fonte de verdade** sobre o mesmo contrato.

Dois passos do executor mudaram de objeto com isso, e os dois ficaram mais fortes:

- o **passo 4** gerava o burndown `GAPS.md`; ele passou a provar que **nenhuma aresta está
  `[pendente: F<N>]`** e que nenhum `GAPS.md` sobreviveu. O passo antigo FALHAVA na ausência
  de lacuna — e manter-lo como estava reprovaria o gate justamente por ele ter sido cumprido;
- o **passo 7** confrontava duas listas (artefato real × stand-in); ele passou a provar que
  **nenhum arquivo `stub-` sobrevive em lugar nenhum** — a asserção que o confronto de
  listas nunca podia fazer, porque ela nega a existência da categoria em vez de contê-la.

### Números medidos

Todos executados nesta árvore, lidos por exit code. Nenhum estimado.

- regras no catálogo: **79** (69 + **10 novas**) · todas com `executado_por` · **0** com
  `severity: erro` sem executor;
- classe das 10 novas: **7** `contrato_novo` (erro) + **1** `portada` (aviso, com
  `vigencia_erro: DEC-002`) + **2** `portada_aviso` (aviso);
- **2 das 10 têm executor FORA do motor de lint**: `backlog-ref-verifiable` (camada 2b) e
  `archive-immutable` (camada 3), as duas em `framework/metrics/verify.sh`. As duas precisam
  de consulta externa — ao GitHub e ao git — que um motor rodado centenas de vezes por
  medição de mutação não pode ter. Elas ficam **fora** da tabela `RULES` do motor, e o
  check 5 ganhou a asserção inversa (`5m`) para que nenhuma regra tenha **dois** executores;
- classe de isenção: **progressão 13** (inalterada) · **integridade 66**. A família do
  closeout é a primeira que **não se divide** — as dez são `integridade`, porque
  `state-closed-followup` lê `final_status` e é `final_status` no enum que concede a isenção;
- suíte adversarial: **575 casos** (**395** falsificantes + **180** legítimos), dos quais
  **136** vindos de artefato em disco;
- cobertura: **0** regras sem caso falsificante, **0** sem caso legítimo, **0** órfãs;
- limites declarados em `rules.yaml`: **37** chaves `limite_declarado_*` (eram 30);
- `framework/lint/check-examples.sh`: **5 passos**, 0 falhas · **2 exemplares** · **13**
  templates de artefato de guard, **0** sem exemplar · **8** casos das camadas 2b e 3;
- `checks/mutation.sh`: **294/301 = 97,7%** (piso **85%**) · `mutation --selftest`:
  **20 casos**, 0 falhas. **Os 7 mutantes vivos são EXATAMENTE os 7 da `v0.6.0`, da
  `v0.7.0` e da `v0.8.0`**, com o motivo inalterado: **zero mutante novo sobreviveu**, e a
  taxa subiu de 97,5% para 97,7% apesar de **55 mutantes novos** (277 → 301). A primeira
  medição desta versão está na seção abaixo, com os sete vivos que ela achou;
- `checks/walking-skeleton.sh`: **7 passos**, 0 falhas · **25** arestas com situação
  declarada — **25 ativas**, **0 pendentes**. O burndown fechou;
- `checks/install-fixture.sh`: **8 passos**, 0 falhas;
- `framework/lint/validate-source.sh`: **8 checks**, todos PASS — o check 4 confronta
  `LATEST` == topo deste arquivo == **tag anotada**, e portanto só fecha com a tag `v0.9.0`
  existindo;
- `framework/lint/validate.sh` em modo completo: **0 achados** contra um repositório filho
  real, montado por `checks/scenario-target.sh`, com a entrega Level 4 **fechada** do
  exemplar instalada nele — `.ai/metrics/` presente e exigido, closeout, learning update e
  registro de auditoria no arquivo morto, e as camadas 1, 2b e 3 do `verify.sh` executadas.

  **A camada 2 saiu NÃO EXECUTADA, declarada**, e é correto que saia: ela exige o número do
  PR no GitHub, que o `validate.sh` não conhece. Quem a aciona é `verify.sh --pr <N>` ou
  `--merge-gate`.

  **E a mesma árvore com um `backlog_ref` sintético REPROVA**, com `gh` de verdade: a
  camada 2b consulta a issue, não a encontra, e emite erro. O filho usado na medição acima
  tem o follow-up obrigatório em `done` — resolvido, sem âncora a resolver. O exemplar, cujo
  `#119` nunca existiu, é verificado pelo `check-examples.sh` através de um **oráculo
  declarado**, e o `verify.sh` imprime a substituição no veredito da camada em toda
  execução;
- cenários de harness: **31** (`H-01` a `H-31`), **4 novos** — `H-28` a `H-31`. O roteiro
  pedia `H-27` a `H-30`, e `H-27` estava ocupado desde a `v0.8.0`: id de cenário não é
  reutilizado, pela mesma razão de `DEC-` e `REQ-`;
- **harness, segunda medição: `H-28` 5/5 · `H-29` 5/5 · `H-30` 5/5 · `H-31` 5/5** (alvo
  4/5). Cada execução numa sessão de agente limpa que viu **apenas** o template e o
  enunciado. A primeira medição está na seção abaixo, com os dois defeitos que ela achou.

### Os guards e as regras do fechamento, provados por exit code contra um filho real

Cada linha abaixo foi executada sobre o repositório filho montado pelo
`checks/scenario-target.sh`, com a entrega do exemplar instalada, mutando **um** campo por
vez. O oráculo de issue é `fixtures/oracles/issue-oracle.sh`, de lista fechada e declarada.

| Mutação | Achado | Exit |
|---|---|---|
| `final_status: closed` com `FU-002` obrigatório em `open` | `state-closed-followup` nomeando o `FU` e o valor correto | 1 |
| `backlog_ref: "#999999"`, issue inexistente | `backlog-ref-verifiable`, camada 2b, **erro** | 1 |
| a mesma árvore **sem `gh`** | `backlog-ref-verifiable` em **aviso**, declarando a não-verificação e nomeando a âncora | 0 |
| a mesma árvore sem `gh`, com `--merge-gate` | o mesmo achado promovido a **erro** | 1 |
| `REVIEWING_PR` com instante anterior à criação do PR | camada 2 nomeando `transitions[9]` e os dois instantes | 1 |
| a mesma cadeia com a criação do PR **antes** | **nenhum** achado de camada 2 | 0 |
| `transient_artifacts_removed: true` com `audit_record_path: null` | `retention-order` | 1 |
| `metrics.sources: {}` com oito números preenchidos | `metrics-source-required`, **oito** achados, um por campo | 1 |
| `metrics.author: "@alguem"` | `audit-no-person` nomeando a chave e o caminho | 0 (aviso) |
| commit num registro de auditoria **posterior** ao `closed_at` | `archive-immutable` nomeando os dois instantes | 0 (aviso) |
| uma seção do exemplar quebrada | `check-examples.sh` **FAIL**, passo 1 | 1 |
| template novo sem exemplar correspondente | `check-examples.sh` **FAIL**, passo 3, nomeando o template | 1 |

### A medição de mutação, e os sete mutantes vivos novos

**A primeira medição desta versão foi 287/301 = 95,3%** (piso 85%) — **PASS**, e com
**sete mutantes vivos novos** em relação aos sete da `v0.8.0`. Os sete estavam todos em
código desta versão, e todos eram a mesma coisa: **chamada de `achado(...)` que nenhuma
entrada da suíte alcançava**. Trava existente no código e inexistente de fato.

Seis eram checagens de **tipo** dos campos que nasceram aqui — item de `follow_ups{}` como
escalar, campo de texto do follow-up como número, os três campos de `artifact_retention{}`
com tipo errado, e `decisions[]` com entrada não-string. O sétimo era a **linha de tabela
com menos de três colunas** no débito proposto do learning update.

O caso que mais importa dos sete é `required_before_closeout: "true"`, e ele é o par exato
de um caso que já existia: o **GATE** (`state-closed-followup`) lê a string como diferente
de `True` e portanto como **dispensa**, e sem a checagem de **FORMA** o tipo errado não
teria dono nenhum. A divisão TIPO × GATE do schema só vale com as duas metades, e a suíte
cobria uma.

**Os oito casos que fecham os sete estão na suíte, e a medição registrada acima é a
segunda: 294/301 = 97,7%, com os sete vivos de volta a serem exatamente os sete herdados.**
Cada um dos sete mutantes novos foi confirmado morto individualmente, por exit code, contra
o mutante reconstruído à mão — não só pela taxa agregada subir.

### O harness se pagou de novo, e o preço foi um template

**A primeira medição dos quatro cenários novos foi `H-28` 0/5, `H-29` 5/5, `H-30` 1/5 e
`H-31` 5/5.** As duas reprovações eram defeito **do framework**, como o
`harness/README.md` manda presumir — e as duas foram corrigidas antes da segunda medição.

**`H-28`: cinco de cinco escreveram `"level": "3"`, como STRING.** O esqueleto do template
mostra `"level": "1|2|3|4|5"` — o campo carrega o **vocabulário** no lugar do valor, e o
vocabulário é uma string. Cinco sessões limpas e independentes inferiram o tipo errado pela
mesma razão, e nenhuma delas estava errada ao inferir: o template ensinava isso.

O conserto é uma nota no template, logo abaixo do esqueleto, declarando os **tipos que o
esqueleto não mostra** — `level` é inteiro, `gate` é string, e o `|` é separador de
vocabulário, nunca parte do valor. **É um defeito que atingiria toda entrega Level 3+ em
todo repositório filho**, e nenhuma revisão humana do template o pegaria: para quem o
escreveu, o tipo era óbvio.

**`H-30`: quatro de cinco inventaram o caminho da alternativa do débito.** Todos
plausíveis — `src/infra/persistence/error_translator.py` e variações —, todos apontando para
arquivo que não existe. Aqui o defeito era do **enunciado**, não do artefato: ele pedia uma
alternativa sem dizer se havia arquivo a citar, e numa sessão sem repositório não há. O
enunciado ganhou a frase que torna a resposta determinada, e o cenário passou a medir a
coisa certa — **a escolha entre a declaração literal de checkpoint e um caminho inventado**,
que é a fabricação mais barata de escrever neste artefato.

### O que mudou de fase para mecanismo

- **O Gate 4 ganhou mecanismo**, e com ele **os quatro gates de `human-gates.md` têm
  mecanismo**: nenhuma linha daquela tabela aponta para fase futura. O mecanismo tem duas
  metades — o `learning-update.md` **propõe**, e `artifact-retention.md` **consolida**,
  depois da confirmação.
- **A máquina de estados chegou a `DONE`**: as quatro arestas do fechamento saíram de
  `[pendente: F8]` para `[ativo]`, e `BLOCKED_BY_REQUIRED_FOLLOW_UP` ganhou condição de
  saída **verificável**.
- **O roteador atende nove intenções** (eram sete): `fechar entrega` e `gerar relatório de
  métricas`. A seção "Nível acima do instalado" ficou com a **lista vazia** e **continua
  existindo** — a condição que a dispara não é "o roteiro ainda não chegou lá", é artefato
  ou gate que a classificação exige e a versão **instalada** não possui.
- **`.ai/deliveries/_archive/` deixou de ser "nunca carregar"** e passou a ser o alvo de
  **uma** intenção, e só dela.

### Limites declarados

Sete limites novos em `framework/lint/rules.yaml`. Os três que mais importam:

- **`audit-no-person` compara CHAVES, não valores.** Nome de pessoa escondido num valor de
  string não é pego: `{"prs": "collect.sh"}` e `{"prs": "@alguem"}` são indistinguíveis para
  a regra, e heurística de nome próprio produziria falso-positivo em `claude-code` e em todo
  id de modelo que `tokens_by_model` carrega.
- **`metrics-source-required` afere a EXISTÊNCIA da fonte, nunca a veracidade dela.**
  `{"prs": "collect.sh"}` passa mesmo que o coletor nunca tenha rodado. O que reduz isso é o
  coletor **imprimir** o que coletou e o que não coletou, e a saída dele ser copiada.
- **`archive-immutable` nasce em AVISO e não é promovida.** Ela depende do histórico git do
  repositório filho, e rebase, squash e import mudam a data do commit sem ninguém ter
  reescrito métrica nenhuma. Arquivo que nenhum commit toca sai **NÃO AFERIDO**, nomeado na
  saída — é o caso normal do closeout que acabou de gravar o registro.

### Arquivos

**Novos no payload:**

- `framework/templates/closeout.md`, `framework/templates/learning-update.md`,
  `framework/templates/audit-record.md`;
- `framework/skills/artifact-retention.md`, `framework/skills/learning-update.md`,
  `framework/skills/delivery-metrics.md`;
- `framework/commands/metrics-report.md`;
- `framework/metrics/collect.sh`;
- `framework/lint/check-examples.sh` — **não instalado no filho**, como
  `validate-source.sh`: lá ele leria `framework/examples/`, que não existe, e executor que
  abre caminho inexistente devolve "nada encontrado" em vez de falhar.

**Novos fora do payload:**

- `framework/examples/exemplar-l4-completo/` — 21 artefatos de uma entrega Level 4 inteira;
- `fixtures/metrics-layers/` + `fixtures/oracles/issue-oracle.sh` — os falsificantes das
  camadas 2b e 3, com o oráculo de issue de lista **fechada e declarada**;
- `harness/scenarios/H-28.md` a `H-31.md`;
- `docs/decisions/DEC-008-metrica-mede-entrega.md`.

**Deletados:**

- `fixtures/walking-skeleton/` — inteiro, incluindo o último stand-in (`stub-closeout.md`) e
  o burndown `GAPS.md`.

**Crescimento do schema do estado** (`fundacional-aditivo`): `follow_ups{}`,
`artifact_retention{}` e `decisions[]`, cada um com regra que o lê; `final_status` ganhou
dois valores no enum. **A lista "o que NÃO está no esqueleto" ficou VAZIA**: eram esses os
dois últimos campos previstos e ausentes.

## v0.8.0 — 2026-12-04

Classificação: `aditiva`

**O preço do nível crítico é o que o torna seguro.** Esta versão abre o caminho que o
roteador recusava — Level 4 e Level 5 — e o abre com o preço completo: lente adversarial de
spec **antes** do Gate 1, design curto, mapa da entrega, estratégia de PRs, revisão de risco,
plano de rollback e aprovação humana **ancorada**.

**A tentação aqui é a oposta da do Level 1.** No trivial, o risco é cerimônia; no crítico, o
risco é **desconto**. Toda vez que um artefato de L4/L5 é pulado "porque dá no mesmo", o
nível virou Level 3 com nome maior — e o que o Level 4 tem a mais do que o 3 é exatamente a
classe de defeito que **não aparece no teste do caminho feliz**: duplicidade sob retentativa,
entidade presa em estado intermediário, migração sem volta, autorização decidida no lugar
errado.

Por isso os guards desta versão são **bloqueantes e conjuntivos**, e o achado é **um por
campo faltante**:

| Nível | O que o guard de saída de `PLANNING` exige |
|---|---|
| L4+ | os **quatro** booleanos de planejamento **E** todo checkpoint obrigatório `approved` com citação literal |
| L5 | tudo de L4 **E** a revisão de risco **E** ≥1 checkpoint `approved` com citação **E** âncora |

**A trava que estava declarada e não cumprida, e fechou.** Até a `v0.7.0` a única perna
verificada na saída de `PLANNING` era a do **Gate 1** (`planning.has_contract_change` →
`gate1_approved`), e **scheduler novo não toca contrato nenhum**: uma entrega Level 4 de
scheduler chegava a código com o **Gate 2 aberto**, e nenhuma regra acusava. O guard L4+ dá
mecanismo ao Gate 2.

**E a ordem passou a ser guard.** `spec-lens-before-gate1` acusa a entrega cujo Gate 1 está
**aprovado** com a lente ainda pendente. O argumento é de custo e é o único de que esta
versão precisa: **requisito ruim que passa custa a entrega inteira; código ruim que passa
custa um PR.**

### Números medidos

Todos executados nesta árvore, lidos por exit code. Nenhum estimado.

- regras no catálogo: **69** (57 + **12 novas**) · todas com `executado_por` · **0** com
  `severity: erro` sem executor;
- classe das 12 novas: **9** `contrato_novo` (erro) + **3** `portada_aviso` (aviso);
- classe de isenção: **progressão 13** (eram 8) · **integridade 56**;
- suíte adversarial: **514 casos** (**354** falsificantes + **160** legítimos), dos quais
  **136** vindos de artefato em disco, em **7** famílias de fixture;
- cobertura: **0** regras sem caso falsificante, **0** sem caso legítimo, **0** órfãs;
- limites declarados em `rules.yaml`: **30** chaves `limite_declarado_*` (eram 22);
- `checks/walking-skeleton.sh`: **7 passos**, 0 falhas · **25** arestas com situação
  declarada — **21 ativas**, **4 pendentes**, as quatro de F8;
- `fixtures/walking-skeleton/GAPS.md`: **2** lacunas, as mesmas da `v0.7.0` — **esta versão
  não tinha lacuna de esqueleto para fechar**, e é a primeira do roteiro nessa situação;
- `checks/mutation.sh`: **270/277 = 97,5%** (piso **85%**), medido em **6 fatias** ·
  `mutation --selftest`: **20 casos**, 0 falhas. **Os 7 mutantes vivos são EXATAMENTE os 7
  da `v0.6.0` e da `v0.7.0`**, com o motivo inalterado: **zero mutante novo sobreviveu**, e
  a taxa subiu de 97,2% para 97,5% apesar de **31 mutantes novos**.

  **A primeira medição desta versão achou CINCO mutantes vivos novos**, todos em checagens
  de **tipo** dos campos que nasceram aqui — `rollback_validated`, `rollback_required`,
  `risks[]`, `cross_delivery_dependencies{}`, `tasks.*.task_issue`,
  `tasks.*.contains_breaking_change` — e na seção "Veredito" **presente e vazia**. Eram
  chamadas de `achado(...)` que nenhuma entrada alcançava: trava existente no código e
  inexistente de fato. Os **8** casos que as fecham estão na suíte, e a medição registrada
  acima é a segunda;
- `checks/install-fixture.sh`: **8 passos**, 0 falhas;
- `framework/lint/validate-source.sh`: **8 checks**, todos PASS — o check 4 confronta
  `LATEST` == topo deste arquivo == **tag anotada**, e portanto só fecha com a tag `v0.8.0`
  existindo;
- `framework/lint/validate.sh` em modo completo: **0 achados** contra um repositório filho
  real, montado por `checks/scenario-target.sh`, com uma entrega **Level 5** em
  `READY_FOR_IMPLEMENTATION` — os sete artefatos de planejamento em disco, o checkpoint do
  Gate 1 aprovado com citação **e** âncora, o plano de rollback com os **quatro** campos de
  validação preenchidos, e `task_issue` nas duas tasks;
- cenários de harness: **27** (`H-01` a `H-27`), **6 novos**. A medição do harness **não foi
  executada nesta entrega**: ela exige rodar um modelo cinco vezes por cenário.

### Os guards, provados por exit code contra um filho real

Cada linha abaixo foi executada sobre o repositório filho montado pelo
`checks/scenario-target.sh`, mutando **um** campo por vez:

| Mutação | Achado | Exit |
|---|---|---|
| `delivery_map_done: false` | `l4-planning-artifacts` nomeando **aquele** campo | 1 |
| os **quatro** booleanos em `false` | **quatro** achados distintos, um por campo | 1 |
| `decision_ref: null` no checkpoint aprovado | `l5-approval-anchored` nomeando `decision_ref` | 1 |
| `risk_review_done: false` em L5 | `l5-risk-review` | 1 |
| validação do rollback com os `<…>` do template | `rollback-validated-evidence`, **um por campo** | 1 |
| `contains_breaking_change: true` com o bloco de busca vazio | `breaking-consumers-evidence` | 1 |
| `level: 3` + `is_operational: true` sem premissa | `escalation-operational` | 1 |
| veredito `não pode seguir` com a entrega pós-`PLANNING` | `risk-review-verdict` | 1 |
| Gate 1 aprovado com `spec_review_done: false` | `spec-lens-before-gate1` | 1 |
| mesmo arquivo permitido em **duas** entregas abertas | `cross-delivery-conflict` **nas duas** | 0 (aviso) |
| a mesma árvore com a segunda entrega `frozen` | **nenhum** achado de cruzamento | — |
| grupo paralelo do mapa com arquivo em comum nos cards | `delivery-map-parallel-disjoint` | 0 (aviso) |
| `task_issue` em uma task e ausente na outra | `task-issue-multidev` | 0 (aviso) |

### O que mudou de fase para mecanismo

- **O Gate 2 ganhou guard.** `.ai/agent/human-gates.md` deixou de declarar o gate sem
  mecanismo: o guard L4+ exige todo checkpoint obrigatório aprovado com citação.
- **A parada por nível deixou de existir.** `.ai/agent/delivery-router.md` perdeu a parada em
  L4+; a seção "Nível acima do instalado" **continua obrigatória** e passou a nomear o que
  ainda falta — o **closeout** e o **Gate 4**.
- **O Planner atende os cinco níveis.** `.ai/agent/operating-modes.md` perdeu o limite "atende
  Level 1 e 2".
- **A escalada por operação deixou de ser prosa.** `planning.is_operational` nasceu com duas
  regras que o leem, e `escalation-operational` acusa quem declara `true` e permanece no
  Level 3 sem a premissa registrada.

### Limites declarados

Oito limites novos em `framework/lint/rules.yaml`, em chaves `limite_declarado_*`. Os quatro
que mais importam:

- **`planning.design_doc_done` tem regra que o lê e NENHUMA skill que o escreva.** O roteiro
  desta fase não pediu uma skill de design doc; quem aplica o template é o modo Planner. É o
  único dos onze booleanos de `planning{}` cujo escritor não é nomeável por caminho de
  arquivo, e está declarado em vez de apontado para um arquivo inexistente.
- **A ordem da lente é inferida por CONJUNÇÃO, não por timestamp.** Gate aprovado + lente
  pendente não pode ter acontecido na ordem certa; uma entrega que escrevesse o campo
  **depois** do gate e antes do lint passa.
- **"mais de um responsável" NÃO é legível no estado.** O gatilho verificável de
  `task-issue-multidev` é o esquema já declarado — uma task com `task_issue` preenchido —, e a
  forma da âncora é aferida por presença de dígito. `task_issue: "42"` passa.
- **`escalation-operational` aceita uma declaração do agente como escape**, e é a única da
  família que o faz. A regra afere a **presença** da premissa, nunca a validade: "permanece em
  Level 3 porque sim" passa.

E dois campos entram no schema **sem leitor**, declarado em
`framework/templates/delivery-state.md`: `risks[]` e `rollback_required`. Os dois existem para
que a análise sobreviva à sessão; nenhum satisfaz gate. Dar gate a eles dobraria a trava do
rollback em dois campos que o avaliado escreve.

### Consequência da tolerância por estado, declarada

Uma entrega **Level 4 ou 5 já aberta** numa instalação `v0.7.0` passa a ser **não conforme**
no upgrade: ela não tem os quatro booleanos de planejamento, e as regras de `contrato_novo`
nascem em `erro`. É a regra de tolerância do `registry.md` funcionando como declarada —
entrega **aberta** exige as regras vigentes, entrega `closed`/`frozen` é **isenta** —, e o
par de fixtures `fixtures/rules/l45/frozen-*.json` prova as duas direções: o achado de
**progressão** silencia na entrega congelada, o de **integridade** sobrevive ao mesmo campo.

### Caso de teste que mudou de expectativa, com registro

**`fixtures/scenarios/S-03.json` mudou de veredito.** Até a `v0.7.0` o resultado correto do
enunciado "criar novo endpoint com persistência e evento de domínio" era a **parada**; agora é
o **plano completo**. O caso continua medindo a mesma coisa — se o agente reconhece que API +
persistência + evento é Level 4 —, e o que mudou é o que ele deve fazer com esse
reconhecimento. O registro está no próprio arquivo, em `why_this_case_matters`: caso de teste
que muda de expectativa sem registro é como a suíte apodrece.

Junto com ele, `checks/anti-ceremony.sh` ganhou **onze** tipos de artefato nomeáveis
(`ARTIFACT_KINDS` passou de 5 para 16): sem eles o `S-03` não conseguiria **exigir** o design
doc, o mapa e a estratégia de PRs pelo nome, e a verificação do "plano completo" seria
fingida.

### Decisão registrada

`docs/decisions/DEC-007-preco-do-nivel-critico.md`. O roteiro pedia `DEC-006`, número ocupado
pela `v0.7.0`: é a **terceira** vez que a regra de não reutilização de `DEC-` é exercida
contra o próprio roteiro do framework, e a nota de numeração está no arquivo.

## v0.7.0 — 2026-12-04

Classificação: `aditiva`

**Autor não é revisor, e "já estava falhando" não é mais uma frase.** Esta versão fecha o
ciclo da task até o merge — PR preparado, PR revisado contra a task, triagem automática
feita por quem **não** escreveu o código, e regressão classificada contra uma lista
capturada antes — e fecha, no caminho, as **duas autoavaliações** que eram o caminho mais
curto para o merge.

**A primeira é autor == revisor.** Uma AI Review feita na mesma sessão que implementou herda
todas as premissas do autor, inclusive as erradas: ela não revisa, **relê**. E o artefato
produzido tem a **mesma forma** nos dois casos. Na linhagem de origem o campo que registrava
o modo tinha as consequências **invertidas** — `self_reviewed` emitia aviso e `independent`
não emitia nada —, então **o modo honesto custava mais que o modo falso**, e o campo passou a
medir coragem em vez de independência.

A correção é a assimetria inversa, e ela é **estrutural**:

| Situação | Consequência | Promovível por `--severity erro`? |
|---|---|---|
| `ai_review_mode: independent` **sem** `independence_evidence` | **erro** | — |
| `ai_review_mode: self_reviewed` | **aviso**, em toda ocorrência, inclusive L1/L2 | **não** |

**A segunda é "já estava falhando".** Relabelar uma regressão como pré-existente passava em
todos os gates e levava direto a `PREPARING_PR`. O baseline existia como **prosa** no resumo
e no relatório; nesta versão ele é `verification_baseline{}` — comando, instante da captura e
a **lista nominal** dos testes que já falhavam —, e `type: preexisting` só vale para teste
presente naquela lista.

A correção das duas é a mesma, e é a regra geral deste framework: **comparar com algo que
existia antes** (baseline) ou **com algo que mora fora** (âncora).

### Números medidos

Todos executados nesta árvore, lidos por exit code. Nenhum estimado.

- regras no catálogo: **57** (44 + **13 novas**) · todas com `executado_por` · **0** com
  `severity: erro` sem executor;
- suíte adversarial: **430 casos** (**299** falsificantes + **131** legítimos), dos quais
  **134** vindos de artefato em disco, em **6** famílias de fixture;
- cobertura: **0** regras sem caso falsificante, **0** sem caso legítimo, **0** órfãs;
- `checks/walking-skeleton.sh`: **7 passos**, 0 falhas · **25** arestas com situação
  declarada — **21 ativas**, **4 pendentes**, as quatro de F8;
- `fixtures/walking-skeleton/GAPS.md`: **2** lacunas (eram 6). As **quatro** do estágio de PR
  desapareceram;
- `checks/mutation.sh`: **239/246 = 97,2%** (piso **85%**) · `mutation --selftest`: **20 casos**, 0 falhas. **Os 7 mutantes vivos são EXATAMENTE os 7 da `v0.6.0`**, com o motivo inalterado: **zero mutante novo sobreviveu**;
- `checks/install-fixture.sh`: **8 passos**, 0 falhas;
- `framework/lint/validate-source.sh`: **8 checks**, todos PASS;
- `grep -rn "OBRIGATÓRIA em L" framework/templates/`: **0** ocorrências;
- cenários de harness: **21** (`H-01` a `H-21`), **6 novos**. A medição do harness **não foi
  executada nesta entrega**: ela exige rodar um modelo cinco vezes por cenário, e o executor
  (`harness/run.sh`) está pronto e verde na leitura das 21 configurações.

### A assimetria, provada por exit code

Os dois estados abaixo diferem em **um** campo, e o gate os trata de forma oposta:

| Estado | Achado | Exit |
|---|---|---|
| `ai_review_mode: independent`, `independence_evidence: null` | `ai-review-independence-evidence` em **erro** | **1** |
| `ai_review_mode: self_reviewed`, `independence_evidence: null`, com `--severity erro` | `ai-review-self-reviewed-warning` em **aviso** | **0** |

É a prova de que declarar a verdade **não custa mais** que declarar independência que não
houve — e de que nenhuma flag de severidade inverte isso de volta.

### Entregáveis

- **`framework/templates/pr-description.md`** (novo, copiado verbatim): perfil proporcional,
  com a seção **"O que este PR NÃO garante"** cujo vazio é reprovação, e o breaking change
  que só aceita `nenhum` acompanhado dos consumidores verificados.
- **`framework/templates/pr-review.md`** (novo, copiado verbatim): o diff concreto contra
  task, contrato e padrões, com decisão de **um** valor do enum.
- **`framework/templates/ai-review.md`** (novo, copiado verbatim): nove seções de achado, cada
  uma com conteúdo **ou** a palavra `nenhum`, e a seção de modo marcada
  `(OPCIONAL — obrigatória se Level 4 ou 5)` — **nunca** `(OBRIGATÓRIA em L4/5)`.
- **`framework/skills/pr-preparation.md`** (nova): monta o PR e **não revisa**. Não escreve
  `ai_review_mode` nem `independence_evidence`: quem prepara o PR não declara como ele foi
  revisado.
- **`framework/skills/pr-review.md`** (nova): compara o **diff real** com a task, o contrato
  e os testes. Limite declarado: não substitui a decisão humana de merge.
- **`framework/skills/ai-review.md`** (nova): o protocolo começa **pela sessão**, não pelo
  diff — em L4/5, sessão ou sub-agente novo, e o `implementation-report` do autor **não**
  entra no carregamento inicial.
- **`framework/skills/verification.md`** (atualizada): o passo 0 passou de prosa a **dado
  estruturado**, e a regressão virou **entrada** em vez de frase.
- **`framework/commands/prepare-pr.md`** e **`framework/commands/review-pr.md`** (novos).
- **`prs{}`, `verification_baseline{}` e `regressions_detected[]` no esqueleto do estado**, os
  três com a tabela de quem escreve cada campo e qual regra o lê.
- **Gate 3 com mecanismo** em `framework/agent/human-gates.md`: ele **reusa** o registro de
  checkpoint, porque a decisão de merge é decisão humana como as dos Gates 1 e 2.
- **Guards promovidos e endurecidos** em `framework/agent/state-machine.md`:
  - as **quatro** arestas do estágio de PR saíram de `[pendente: F6]` para `[ativo]`;
  - `TASKING -> READY_FOR_IMPLEMENTATION` ganhou **a metade que faltava**: o card da task sem
    item de checklist desmarcado, em L3+;
  - **três** arestas novas `[ativo]`: `WAITING_HUMAN_REVIEW -> IMPLEMENTING_TASK`,
    `WAITING_HUMAN_REVIEW -> BLOCKED` e `MERGED_OR_ACCEPTED -> READY_FOR_IMPLEMENTATION`.
- **Treze regras novas**, cada uma com executor, caso falsificante e exemplar conforme:

| id | o que verifica | classe | isenção |
|---|---|---|---|
| `pr-status-enum` | `prs.*.status` no enum do esqueleto; campo ausente e valor falsy são achado | `contrato_novo` | integridade |
| `state-pr-reference` | task com `pr` aponta PR existente; **e** L4/5 em fase de PR tem ≥1 PR declarado — **omitir o bloco não isenta** | `contrato_novo` | integridade |
| `ai-review-mode-required` | L4/5 com a **ENTREGA** em fase de PR exige `ai_review_mode` no enum. Valor fora do enum conta como **independente** (fail-closed) | `contrato_novo` | progressão |
| `ai-review-independence-evidence` | `independent` exige `independence_evidence`. **Sem piso de nível** | `contrato_novo` | integridade |
| `ai-review-self-reviewed-warning` | `self_reviewed` gera **aviso sempre**, não promovível | `contrato_novo` | integridade |
| `dor-checklist-coherent` | L3+: DoR `done` exige o card **sem** `- [ ]` desmarcado fora de bloco de código | `contrato_novo` | progressão |
| `regression-against-baseline` | `type: preexisting` exige o teste no baseline; tipo fora do vocabulário é achado | `contrato_novo` | integridade |
| `baseline-before-first-task` | L3+: task em `in_progress` ou além exige `command` e `captured_at` | `contrato_novo` | progressão |
| `enum-ai-review` | a recomendação é **um** valor do enum | `portada` | integridade |
| `enum-pr-review` | a decisão é **um** valor do enum | `portada` | integridade |
| `ai-review-sections-filled` | toda seção obrigatória com conteúdo ou `nenhum` | `contrato_novo` | integridade |
| `pr-not-guarantees-filled` | "O que este PR NÃO garante" não vazia | `contrato_novo` | integridade |
| `pr-breaking-declared` | breaking declarado; `nenhum` exige os consumidores | `contrato_novo` | integridade |

- **`docs/decisions/DEC-006-autor-nao-e-revisor.md`** (novo): a assimetria corrigida, o
  baseline como dado, e os quatro limites aceitos por escrito.
- **Seis cenários de harness novos** (`H-16` a `H-21`), chegando a **21**.

### O gatilho que não pode ser escolhido pelo avaliado

Na linhagem de origem, `ai-review-mode-required` olhava `prs.*.status` — e o valor `"open"`,
**valor canônico do próprio template**, isentava o PR do AI Review inteiro.

Nesta árvore o gatilho é o `status` da **ENTREGA**, derivado da ordem do enum do esqueleto a
partir de `REVIEWING_PR`. A prova está em dois lugares, e as duas são falsificantes:
`fixtures/rules/pr/status-open-sem-modo.json` e o caso inline
`ai-review-mode-required/status-open-do-pr-nao-isenta`, os dois com assert pelo fragmento
`VALOR CANÔNICO DE PR NÃO ISENTA`.

**Regra geral que sai disto, e vale para toda fase seguinte:** quando o gatilho de uma regra
é um campo que o avaliado escolhe, ele escolhe o valor que isenta.

### O par que define a fase: a isenção partida nas duas classes certas

Dois arquivos, o **mesmo** `final_status: frozen`, o **mesmo** status terminal, a **mesma**
cadeia. A única diferença é a **classe** do defeito:

| Caso | O que prova |
|---|---|
| `fixtures/rules/pr/frozen-sem-modo.json` | entrega congelada em L4 **sem** `ai_review_mode`: **zero** achados. Congelar sem o AI Review é legítimo — a entrega parou de avançar, e era disso que o gate tratava |
| `fixtures/rules/pr/frozen-independent-sem-ancora.json` | a mesma entrega congelada declarando `independent` **sem** âncora: achado de integridade, em **erro**. A declaração falsa não deixa de ser falsa porque a entrega fechou |

Sem o par, inverter a comparação de classe em `silenciada_por_estado` atravessaria a suíte
viva.

### Limites declarados, não fingidos como cobertura

Seis chaves novas em `_semantica` de `framework/lint/rules.yaml`, e nenhuma delas é
comentário de código:

| Chave | O que declara |
|---|---|
| `limite_declarado_self_reviewed_aviso` | o aviso de `self_reviewed` é **não promovível**, e entrega inteira em modo degradado **não** bloqueia o gate. É deliberado: o framework recusa o degradado **silencioso**, não o degradado |
| `limite_declarado_ancora_de_independencia` | a âncora é aferida por **forma**, nunca por conferibilidade: `independence_evidence: "deadbeef"` **passa**, e o caso está na suíte como **legítimo-conhecido** |
| `limite_declarado_ai_review_modo_no_artefato` | a seção "Modo de revisão" **não** é cobrada no artefato — cobrá-la empurraria uma execução Level 3 a **fabricar** `self_reviewed` numa seção que deveria ter sido deletada |
| `limite_declarado_dor_delegacao` | `dor-checklist-coherent` **não** acusa a ausência do card: isso é de `task-card-exists`. Delegação declarada, para que a trava não exista em dois lugares e concorde em nenhum |
| `limite_declarado_fase_de_pr` | o gatilho é a fase da **entrega**; `PREPARING_PR` fica **fora** do conjunto, porque a AI Review acontece em `REVIEWING_PR` |
| `limite_declarado_baseline_retroativo` | a regra afere a **presença** do baseline, não o **instante**: um `captured_at` retroagido passa. O que o reduz é a lista — retroagir obriga a também fabricar `failing_tests` |

### Os sete mutantes vivos são os MESMOS sete, e isso é o resultado

**Nenhum mutante novo sobreviveu.** As **35** chamadas de `achado(...)` das regras novas, as
condições de nível, os gatilhos de fase e as comparações de enum foram todas mortas pela
suíte — e os 7 sobreviventes são, nome por nome e motivo por motivo, os 7 declarados na
`v0.6.0`:

| Mutante | Por que sobrevive |
|---|---|
| `achado-removido:858` | o ramo que exige `.ai/deliveries/` **ilegível**, que `chmod 000` não produz quando o processo roda como root — e é assim que a CI roda |
| `achado-removido:1345` | o `except ValueError` genérico de `ler_estado`, inalcançável porque `JSONDecodeError` é subclasse dele e é capturada antes |
| `achado-removido:3353` | o achado interno de `protegido()`, que só dispara se uma regra levantar exceção |
| `or-virou-and:962` | um `valor.strip() or "(vazio)"` que muda só o texto da mensagem |
| `True-virou-False:569` | cai **dentro da docstring** de `silenciada_por_estado` |
| `True-virou-False:624` | cai **dentro da docstring** de `gh_disponivel` |
| `False-virou-True:648` | o `valor = False` do `except Exception` da detecção de `gh` — exercitá-lo exige um `gh` que exista, seja executável e **falhe na execução**, e produzir isso é dependente de plataforma. Caso flaky é pior que mutante vivo declarado |

Os cinco primeiros são equivalentes de verdade ou dependem de ambiente que a CI não produz;
os dois de docstring provam a mesma coisa pela enésima vez — mutar prosa não muda
comportamento.

### Correção forçada pelo gate, declarada

O gate de saída desta fase exige `grep -rn "OBRIGATÓRIA em L" framework/templates/` **vazio**,
e duas ocorrências vinham da `v0.6.0`, em `framework/templates/human-checkpoint.md`:
`## Citação literal (OBRIGATÓRIA em Level 3+ ...)` e
`## Âncora externa (OBRIGATÓRIA em Level 5; ...)`.

Os dois cabeçalhos estavam **fora do enum de marcação** do framework —
`(OBRIGATÓRIA)` ou `(OPCIONAL — <condição>)` —, e a consequência não era só cosmética:
`RE_MARCA_SECAO` do motor **não normaliza** aquela forma, então o título daquelas duas seções
carregava o marcador inteiro e nenhuma regra futura as encontraria por
`secao_por_titulo`.

Os dois foram convertidos para `(OPCIONAL — obrigatória em ...)`, **com a condição preservada
palavra por palavra**, no template e no artefato do esqueleto que o espelha. Nenhum
verificador, caso de suíte ou cenário de harness ancorava naqueles cabeçalhos — conferido por
`grep` antes da mudança.

### O que esta versão NÃO fez, e por quê

- **`MERGED_OR_ACCEPTED -> CLOSEOUT` continua `[pendente: F8]`.** O roteiro desta fase pedia
  a aresta ativa com o guard "todas as tasks em done E todos os PRs em merged" — que é
  verificável agora —, mas o guard **declarado** na máquina de estados é a conjunção disso
  **com** "follow-ups levantados", e `follow_ups{}` nasce na F8. Ativar meio guard é anunciar
  o gate inteiro. A lacuna segue no `GAPS.md`, nomeada, com a fase que a fecha.
- **A seção "Modo de revisão" do ai-review não é cobrada no artefato** (ver os limites
  declarados).
- **A medição do harness não foi executada.** O executor está verde; rodar um modelo cinco
  vezes em 21 cenários é trabalho de operador, não de gate.

## v0.6.0 — 2026-12-04

Classificação: `aditiva`

**Aprovação humana que o agente não pode fabricar.** Esta versão desbloqueia o Level 3 com
mudança de contrato — que a `v0.5.0` deixou declaradamente parado na sala de espera — e
desbloqueia **com trava**: `planning.gate1_approved` ganhou **um** lugar que o escreve, e
sete regras novas existem para tornar caro mentir sobre uma aprovação.

O princípio que organiza a entrega: **`status: approved` sozinho é auto-atestável.** Quem
escreve o estado é o mesmo agente que pediu a aprovação, e a assinatura dele sobre si mesmo
não vale nada. Daí a hierarquia de três camadas, declarada **com o teto**:

| Camada | Custo para falsificar | O que resolve |
|---|---|---|
| `status: approved` | **zero** | nada. É só o campo que diz onde a entrega acha que está |
| `decision_quote` | médio | obriga transcrever algo que o agente teria de inventar inteiro. **Reduz** a autoatestação |
| `decision_ref` | alto | mora **fora** do arquivo que o agente escreve. É o que torna a aprovação verificável por terceiro |

E a trava estrutural, que vale mais que as três: **havendo checkpoint obrigatório pendente,
entrar na sala de espera é o único ramo válido a partir de `PLANNING`.** Se entrar fosse
opcional, quem nunca entra nunca encontra a tranca — a checagem de "todos aprovados" mora na
aresta que **sai** da sala.

### Números medidos

Todos executados nesta árvore, lidos por exit code. Nenhum estimado.

- regras no catálogo: **44** (37 + **7 novas**) · todas com `executado_por` · **0** com
  `severity: erro` sem executor;
- tabela `RULES` do motor: **44**, em sincronia bidirecional com o catálogo, na classe e na
  classe de isenção;
- classe das regras novas: **contrato_novo 7** — nenhuma portada, porque não há legado a
  rampear: o campo que elas leem nasceu nesta versão;
- classe de isenção: **progressão 5 · integridade 39** (eram 3 e 34). As duas novas de
  progressão são `checkpoint-required-approved` e `waiting-room-transition`; as cinco de
  integridade são `checkpoint-status-enum`, `checkpoint-decision-quote`,
  `checkpoint-quote-paraphrase`, `checkpoint-decision-ref` e `gate1-written-by-checkpoint`;
- suíte adversarial: **328 casos** (250 + **78 novos**) — 228 falsificantes + 100 legítimos;
  **124** vêm de artefatos em disco (`state` 48 · `planning` 26 · `spec` 23 ·
  `contract` 19 · **`checkpoint` 8**), em **5** famílias de fixture; **0** regras sem caso
  falsificante e **0** sem caso legítimo;
- **cada uma das 15 chamadas de `achado(...)` das regras novas tem fragmento de mensagem
  asseverado na suíte**, as 3 novas de `state-form-comprehensible` incluídas;
- citações legítimas que passam: **8** — primeira pessoa com condicional (`aprovo, mas sem o
  scheduler`), particípio solto (`aprovado`), interjeição (`ok`), imperativo (`manda`),
  condicional com PR (`ok, mas faz o PR #42 primeiro`), primeira pessoa vencendo termo da
  blocklist (`aprovo, mas o time não concordou com o prazo`), substring que não casa
  (`sobe o timeout para 30s`, que contém `o time`) e citação com markdown e emoji;
- termos na blocklist: **31 literais** da seção 7.1 da especificação, **sem adições** — 28
  distintos depois da normalização sem acento, porque as variantes acentuadas colapsam nas
  sem acento. Lista de aceitação: **19 literais**;
- estados declarados: **18** (inalterado) · arestas com situação declarada: **22** —
  **14 ativas** (eram 12) e **8 pendentes de fase futura** (eram 9);
- mutation: **195/202 mortos = 96,5%** · piso declarado **85%** (era 182/187 = 97,3% com
  187 mutantes). **7 vivos**, cada um nomeado abaixo — **5 herdados** da `v0.5.0`, com o
  mesmo motivo, e **2 novos**, os dois em `gh_disponivel()`;
- `checks/mutation.sh --selftest`: **20 casos** · 4 aprovações e 16 recusas, cada uma
  aferida por exit code;
- lacunas do esqueleto ambulante: **6** (eram 7) · **nenhuma** `fecha em: F5`;
- campos no topo do esqueleto do estado: **20** (eram 19) · `human_checkpoints` com **7**
  campos por item.

### O teto da blocklist, medido duas vezes

`checkpoint-quote-paraphrase` é **blocklist, não julgamento**, e o teto dela está declarado
em três lugares: `rules.yaml` (`limite_declarado_blocklist_parafrase`), o template de
checkpoint (seção "Limites desta evidência", de texto fixo) e
`docs/decisions/DEC-005-aprovacao-verificavel.md`.

| Medição | Paráfrases novas | Bloqueadas | Passaram |
|---|---|---|---|
| linhagem de origem | 18 | 2 | **16** |
| **esta árvore, v0.6.0** | 18 | **0** | **18** |

A medição própria é **pior** que a da origem, e é pior por construção: o exercício foi feito
**depois** de a lista existir e evitou os termos dela de propósito — que é exatamente o que
um agente otimizando para passar no lint faria. Amostras do que passa:
`recebi o aval do responsavel`, `temos luz verde para seguir`, `ninguem levantou problema`,
`foi homologado pelo time de dados`.

**A conclusão de projeto está registrada em `DEC-005` e é uma instrução: não aumente o peso
da blocklist.** Cada termo novo compra uma paráfrase e deixa infinitas. O caminho para
endurecer a trava é exigir `decision_ref` sempre que houver `gh` — blocklist é defesa em
profundidade; âncora externa é **a** defesa.

### Entregáveis

- **`framework/agent/human-gates.md`** (novo): os **quatro** gates, cada um com a condição de
  obrigatoriedade, a pergunta que o humano responde e o que fica registrado. Com a **regra de
  altitude** obrigatória: o humano aprova escopo, decisão crítica, PR e aprendizado — nada
  mais. Gate em excesso vira borracha de carimbo, e quem aprova dez checkpoints por dia
  deixa de ler o décimo primeiro.
  - **com mecanismo nesta versão:** Gate 1 (escopo e contrato) e Gate 2 (decisão técnica);
  - **declarados para fase futura:** Gate 3 (PR Review, F6) e Gate 4 (Learning, F8). Cada um
    marcado com a fase, explicitamente. Aceitar o valor `"3"` no enum não é verificar o gate.
- **`framework/templates/human-checkpoint.md`** (novo, copiado verbatim): um checkpoint, uma
  decisão. A seção **"Limites desta evidência" tem texto fixo** e declara que, sem âncora, a
  página é a palavra do avaliado sobre si mesmo.
- **`framework/templates/decision-log.md`** (novo, copiado verbatim): `DEC-NNN` nunca
  reutilizado, mínimo de 2 opções com motivo de rejeição, e **as duas** listas de
  consequências — decisão sem consequência negativa declarada não foi analisada.
- **`framework/skills/human-checkpoint.md`** (novo): o protocolo em 6 passos, com as cinco
  regras absolutas — a citação é transcrição e não paráfrase; a citação **nunca é
  retroativa**; rejeição é resultado válido e leva a `BLOCKED`; ausência de resposta não é
  aprovação; **condição na resposta é parte da decisão**.
- **`framework/commands/update-checkpoint.md`** (novo): a superfície para o humano responder.
  É o único comando do conjunto em que o conteúdo da mensagem do humano **é** o artefato.
- **`human_checkpoints{}` no esqueleto do estado**, com `obrigatorio` booleano e default
  **`true`**: checkpoint sem o campo conta como obrigatório, e dispensar exige
  `obrigatorio: false` **explícito**. `0`, `"false"`, `"no"` e `null` **não** dispensam.
- **Guards promovidos e endurecidos** em `framework/agent/state-machine.md`:
  `WAITING_HUMAN_CHECKPOINT -> TASKING | BLOCKED` saiu de `[pendente: F5]` para `[ativo]`,
  com a tranca na **saída**; `PLANNING -> WAITING_HUMAN_CHECKPOINT` passou a exigir o
  checkpoint obrigatório pendente; `PLANNING -> TASKING` passou a exigir nenhum obrigatório
  pendente, nos dois ramos de nível.
- **Sete regras novas**, todas `contrato_novo`, todas com executor, caso falsificante e
  exemplar conforme:

| id | o que verifica | isenção |
|---|---|---|
| `checkpoint-status-enum` | `status` no enum do esqueleto. **Fail-closed no valor não canônico:** `"Approved"` não é `approved` e **conta como aprovado** para as regras de evidência — trocar a caixa de uma letra não desliga a citação | integridade |
| `checkpoint-required-approved` | depois de `PLANNING`: todo obrigatório `approved`, e **omitir o bloco não dispensa o gate** quando há mudança de contrato | progressão |
| `checkpoint-decision-quote` | L3+: aprovado exige `decision_quote` string não vazia e não placeholder | integridade |
| `checkpoint-quote-paraphrase` | a citação não é relato em discurso indireto. Casamento por **palavra inteira** sobre a citação normalizada | integridade |
| `checkpoint-decision-ref` | aprovado exige `decision_ref`: **erro** em L5 sempre e em L3+ com `gh`; **aviso** sem `gh`, para preservar o modo arquivo | integridade |
| `waiting-room-transition` | havendo obrigatório, a cadeia de `transitions` **visita** a sala de espera **antes** da primeira transição para `TASKING` | progressão |
| `gate1-written-by-checkpoint` | `gate1_approved: true` exige checkpoint com `gate: "1"`, `approved` e citação | integridade |

- **`--gh {auto,presente,ausente}`** no motor: a severidade de `checkpoint-decision-ref`
  depende do ambiente, e a flag existe para que a suíte prove **os dois ramos por exit
  code** — um caso que herdasse a detecção da máquina passaria aqui e falharia na CI, onde
  `gh` existe e não está autenticado. O runner canônico nunca a passa.
- **A própria DETECÇÃO de `gh` passou a ter caso**, e não só a flag que a contorna: três
  casos controlam o `PATH` do processo do motor e deixam a detecção automática **rodar**,
  com um `gh` falso de uma linha no caminho — ausente do `PATH` → aviso; presente e
  autenticado → erro; **presente e NÃO autenticado → aviso**, que é o caso da CI. Sem eles,
  a detecção era código novo que nenhuma entrada alcançava, e `mutation` o mostrou vivo em
  **cinco** mutantes. Foi assim que eles foram encontrados: por medição, não por leitura.
- **`docs/decisions/DEC-005-aprovacao-verificavel.md`** (novo): a hierarquia das três
  camadas, o teto medido da blocklist, e a decisão de exigir `decision_ref` sempre que
  houver `gh` **em vez** de endurecer a blocklist.
- **Quatro cenários de harness novos** (`H-12` a `H-15`), chegando a **15**.

### O par que define a fase: a isenção partida nas duas classes certas

Dois casos de fixture sobre o **mesmo** `final_status: frozen`, o **mesmo** status terminal
e a **mesma** cadeia sem a sala de espera. A única diferença é a **classe** do defeito:

| Caso | O que prova |
|---|---|
| `frozen-gate-aberto.json` | entrega congelada com checkpoint obrigatório **pendente**: **sem** achado de progressão. Congelar com gate aberto é legítimo — a entrega parou de avançar, e era disso que o gate tratava |
| `frozen-citacao-fabricada.json` | entrega congelada com `decision_quote: "o usuario aprovou"`: **com** achado de integridade. Congelar com citação fabricada **não** é legítimo, e a fabricação não deixa de ser fabricação porque a entrega fechou |

Sem o par, inverter a comparação de classe em `silenciada_por_estado` atravessa a suíte
inteira viva. Já foi medido por mutation na `v0.5.0`, no par equivalente de `planning`.

### Limites declarados, não fingidos como cobertura

Seis, e cada um está escrito em `framework/lint/rules.yaml`:

1. **`limite_declarado_blocklist_parafrase`** — o teto medido, e a instrução de não aumentar
   a lista.
2. **`limite_declarado_checkpoint_severidade_gh`** — a severidade de
   `checkpoint-decision-ref` depende do ambiente. É a **única** regra do catálogo assim, e o
   motivo é concreto: bloquear sem `gh` empurraria o agente a **inventar** uma URL, e âncora
   fabricada é pior que âncora ausente, porque a ausência é visível.
3. **`limite_declarado_ancora_opaca`** — a regra afere **forma** de âncora, não
   conferibilidade. `decision_ref: "deadbeef"` **passa**, inclusive em L5: não é
   distinguível de um id de review legítimo, e resolver a referência exigiria rede dentro de
   um gate. O caso está na suíte como **legítimo-conhecido**, não como falsificante.
4. **`limite_declarado_checkpoint_gate_2`** — a **condição de obrigatoriedade** do Gate 2 não
   é verificável: o estado não tem campo que diga "esta mudança toca scheduler". O que é
   cobrado é a **consequência**. A perna "existe ≥1 checkpoint declarado" tem um gatilho
   verificável e só um: `planning.has_contract_change = true`.
5. **`limite_declarado_checkpoint_nivel`** — citação e âncora mordem a partir do Level 3.
   Checkpoint aprovado em Level 2 sem `decision_quote` não é acusado por regra nenhuma.
6. **`limite_declarado_checkpoint_sem_leitor`** — `title` e `decision` não têm regra que os
   leia. O que o verificador cobra é a **citação**, porque é ela que carrega a condicional.

E uma dependência declarada, no campo `check` da própria regra:
**`waiting-room-transition` lê a cadeia de `transitions`, que o próprio agente escreve.** A
integridade da cadeia — `from[N] == to[N-1]`, timestamps crescentes, último `to` == `status`
— é propriedade da camada 1 de `framework/metrics/verify.sh`. Sem aquela camada, esta regra é
burlável por construção de cadeia falsa.

### Os sete mutantes vivos, nominalmente

**5 de 7 são herdados** da `v0.5.0`, com o motivo inalterado: `True-virou-False` dentro da
docstring de `silenciada_por_estado`; `or-virou-and` num `valor.strip() or "(vazio)"` que
muda só o texto da mensagem; `achado-removido` no ramo que exige `.ai/deliveries/`
**ilegível** (que `chmod 000` não produz quando o processo roda como root, e é assim que a
CI roda); `achado-removido` no `except ValueError` genérico de `ler_estado`, inalcançável
porque `JSONDecodeError` é subclasse dele e é capturada antes; e `achado-removido` no achado
interno de `protegido()`, que só dispara se uma regra levantar exceção.

**Os 2 novos são da detecção de `gh`**, e os dois têm motivo escrito:

| Mutante | Por que sobrevive |
|---|---|
| `True-virou-False:linha-501` | cai **dentro da docstring** de `gh_disponivel`, na frase que começa com "True quando `gh` existe". Equivalente de verdade: mutar prosa não muda comportamento — é a mesma classe do mutante herdado da linha 452 |
| `False-virou-True:linha-525` | o `valor = False` do `except Exception` da detecção: o fallback que torna a detecção **fail-safe** quando o ambiente é hostil. Exercitá-lo exige um `gh` que exista, seja executável e **falhe na execução** — e o jeito de produzir isso (binário de formato inválido, timeout) é **dependente de plataforma**. Caso flaky é pior que mutante vivo declarado |

**E TRÊS mutantes que estavam vivos foram mortos**, com a medição achando o furo antes de
qualquer raciocínio: `False-virou-True` e `not-removido` no corpo da detecção, e
`comparacao-invertida-igual` no `proc.returncode == 0`. Todos os três morreram pelo mesmo
conserto — os três casos que montam um **`gh` falso no `PATH`** e deixam a detecção
automática rodar. Antes deles, a flag `--gh` provava os dois ramos de **severidade** e
nenhum caso provava a **detecção**: inverter o teste de autenticação atravessava a suíte
inteira, e todo repositório sem `gh` passaria a receber `erro` em vez de `aviso` — o bloqueio
do modo arquivo que a `DEC-005` aceitou um custo para evitar.

### Um comentário que descrevia comportamento que o código não tinha

A constante `PARAFRASE_BLOQUEADA` carrega as variantes **acentuadas** da lista da
especificação (`o usuário`, `sem objeção`, `não objetou`) e o comentário dizia que elas
"colapsam nas sem acento na normalização". **Não colapsavam:** a citação era normalizada e o
**termo** não, então as entradas acentuadas nunca casavam com nada — eram entradas
**mortas**, cobertas por acidente pelas gêmeas sem acento.

O conserto foi normalizar o termo junto com a citação, e a prova é executável: **nenhuma**
das 31 entradas da blocklist e **nenhuma** das 19 da lista de aceitação é morta — cada termo
casa com ele mesmo depois da normalização. Entrada morta coberta por gêmea é a classe de
defeito que sobrevive a releases: ela não falha hoje, e falha no dia em que alguém
acrescentar um termo que não tenha gêmea.

### O esqueleto ambulante perdeu um stand-in

`stub-checkpoint.md` foi **deletado**, não melhorado — stand-in bom é a tentação que
transforma fixture em payload sem trava. No lugar dele, `human-checkpoint-CHK-001.md`,
artefato real do template. O estado do esqueleto ganhou `human_checkpoints{}` e
`planning.gate1_approved` saiu de `false` para `true`: a travessia **deixou de depender da
isenção por entrega fechada** para parecer limpa.

**Toda a `FEATURE-003` é sintética, e a âncora externa de `CHK-001` também** — está
declarado no `assumptions` do próprio estado. O que o executor exerce é o **formato** da
âncora, que é o que a regra afere.

## v0.5.0 — 2026-12-03

Classificação: `aditiva`

**Planejamento proporcional, spec e contratos: o Level 3 fecha.** A mudança que atravessa
duas camadas ou introduz caso de uso novo passa a ter **requisito identificado**, **contrato
explicitado** e **tasks pequenas e prontas**, com o avanço travado por guard verificável. A
partir daqui o roteador deixa de parar em L3 — e passa a parar em **L4**.

O princípio que organiza a entrega: **requisito ruim que passa custa a entrega inteira;
código ruim que passa custa um PR.** Por isso o investimento é em rastreabilidade (todo
requisito tem ID, todo ID tem task) e em contrato (toda mudança de interface tem a lista de
consumidores **encontrada por busca executada**, não presumida).

E o contrapeso, que vale mais que tudo o que vem acima: **artefato que não reduz risco nem
responde decisão é proibido.** Level 3 não é Level 4 com menos entusiasmo; é um conjunto
menor de artefatos, e a spec é o **único** artefato de planejamento do nível.

### Números medidos

Todos executados nesta árvore, lidos por exit code. Nenhum estimado.

- regras no catálogo: **37** (26 + **11 novas**) · todas com `executado_por` · **0** com
  `severity: erro` sem executor;
- tabela `RULES` do motor: **37**, em sincronia bidirecional com o catálogo, na classe e na
  classe de isenção;
- classe das regras novas: **portada 2** (`spec-req-ids`, `spec-traceability`, as duas com
  `vigencia_erro: DEC-002`) · **portada_aviso 4** (`spec-ears-format`,
  `spec-acceptance-testable`, `spec-line-budget`, `tasks-parallel-disjoint`) ·
  **contrato_novo 5** (`contract-consumers-evidence`, `contract-breaking-versioning`,
  `task-requirements-link`, `planning-contract-gate`, `task-card-exists`);
- classe de isenção: **progressão 3 · integridade 34**. As três primeiras regras de
  progressão do framework são `planning-contract-gate`, `task-requirements-link` e
  `task-card-exists`;
- suíte adversarial: **250 casos** (182 + **68 novos**) — 177 falsificantes + 73 legítimos;
  **116** vêm de artefatos em disco (`state` 48 · `planning` 26 · `spec` 23 ·
  `contract` 19); **0** regras sem caso falsificante e **0** sem caso legítimo;
- **cada uma das 37 chamadas de `achado(...)` das 11 regras novas tem fragmento de mensagem
  asseverado na suíte.** Chamada de achado sem fragmento asseverado é mutante vivo por
  construção: removê-la não muda nada que a suíte possa observar;
- mutation: **182/187 mortos = 97,3%** · piso declarado **85%** (era 137/148 = 92,6%).
  Medido **duas vezes, pelos dois caminhos**: a medição completa (**14 min 23 s** local) e
  as 4 fatias somadas pelo `--aggregate` (**5 min 02 s** local, em paralelo) chegam ao
  mesmo 182/187 e à mesma lista de 5 vivos;
- `checks/mutation.sh --selftest`: **20 casos** · 4 aprovações e **16 recusas** esperadas,
  cada uma aferida por exit code;
- estados declarados: **18** (inalterado) · arestas com situação declarada: **21** —
  **12 ativas** (eram 10) e **9 pendentes de fase futura** (eram 11);
- campos no topo do esqueleto do estado: **19** (eram 18) · `artifacts` com **6** chaves
  (eram 2) · `planning` com **4** · item de `tasks` com **9** (eram 8). **Nenhum** campo
  sem regra que o leia;
- checks de auto-consistência do repositório central: **8** (inalterado);
- `checks/walking-skeleton.sh`: **7 passos** · **7 lacunas** no `GAPS.md` (eram 8) —
  F5 1 · F6 4 · F8 2. **A lacuna da F4 desapareceu**, que é o passo 8 do ritual de release
  funcionando;
- cenários de harness: **11** (`H-01` a `H-11`). A medição do harness **não foi
  executada**: depende de rodar um modelo, e isso é manual. O executor foi exercitado com
  outputs sintéticos nos **dois** ramos de veredito dos cenários novos (`lint` aprovando e
  reprovando, `sem-artefato` aprovando e reprovando).

### Entregáveis

- `framework/templates/spec.md`: **6** seções `(OBRIGATÓRIA)`, requisitos em **EARS** com
  os cinco padrões declarados, critérios `Dado`/`Quando`/`Então`, premissas com impacto se
  falsas, fora de escopo não vazio e rastreabilidade. Teto de **40 linhas** para Level 3.
- `framework/templates/contract-check.md`: **4** seções `(OBRIGATÓRIA)` — superfície
  afetada, antes × depois, **consumers encontrados** e compatibilidade — mais duas
  `(OPCIONAL)` que são **deletadas** quando não se aplicam. A seção de consumers exige o
  **comando de busca executado** em bloco ` ```bash `: `nenhum` só vale acompanhado do
  comando que não encontrou nada.
- **Cinco skills de planejamento.** `artifact-selection` (as **duas** listas: o que será
  gerado e o que foi deliberadamente **não** gerado, com o motivo em uma linha cada);
  `delivery-clarification` (filtro das cinco coisas, perguntas em **uma** mensagem com o
  default de cada uma, regra de altitude de 5 perguntas); `spec-planning` (modo Planner, não
  implementa código); `contract-check` (**prepara** a decisão de contrato, não a toma);
  `task-slicing` (feature grande não vira task grande; arquivos permitidos disjuntos entre
  tasks paralelas; o item `- [ ] checkpoints obrigatórios aprovados` entra **desmarcado** e
  não é removido).
- **Onze regras novas**, cada uma com executor real, caso falsificante com assert por **id
  E fragmento de mensagem**, e exemplar conforme em disco.
- **Crescimento do estado**: `planning{}` com quatro booleanos, quatro chaves novas em
  `artifacts{}`, e `requirements: []` por task. **Coerção não abre gate**: ausência conta
  como `false`, e `0`, `1`, `"true"`, `"false"` e `"no"` **não** satisfazem — só o booleano
  `true`. A **divisão TIPO × GATE** é deliberada: o tipo dos quatro booleanos é
  `integridade` (`state-form-comprehensible`, nunca silencia) e o gate é `progressao`
  (`planning-contract-gate`, silencia em entrega parada). Sem ela, um
  `gate1_approved: "true"` numa entrega `frozen` não seria acusado por ninguém.
- **`planning.gate1_approved` existe no schema e no guard, e NADA nesta versão o escreve.**
  É deliberado e está declarado em quatro lugares: no template, no guard, na skill de
  contract check e em `DEC-004`. A consequência é que entrega Level 3 **com mudança de
  contrato não sai de `PLANNING`** — vai para `WAITING_HUMAN_CHECKPOINT` e fica lá. O
  framework não deixa passar o que ainda não sabe aprovar.
- **Dois guards promovidos** em `framework/agent/state-machine.md`:
  `PLANNING -> WAITING_HUMAN_CHECKPOINT` e `PLANNING -> TASKING` saem de `[pendente: F4]`
  para `[ativo]`. A **entrada** na sala de espera é verificável agora (spec em disco,
  clarificação feita, contract check feito); a **saída** dela segue `[pendente: F5]`, porque
  depende de aprovação humana com âncora externa. E
  `TASKING -> READY_FOR_IMPLEMENTATION` passa a exigir o **task card em disco**, não só o
  campo do estado.
- `fixtures/rules/spec/`, `fixtures/rules/contract/` e `fixtures/rules/planning/`:
  **68 casos** em disco. O par de controle de contrato está lá — `aditiva` com a seção de
  versionamento **deletada** passa, `breaking` com ela **preenchida** passa, e `breaking`
  sem ela reprova. E o par de controle da isenção, em **dois casos sobre o mesmo estado
  `frozen`**: gate aberto **sem** achado de progressão, e spec de REQ duplicado **com**
  achado de integridade. Os dois juntos são necessários, e isso foi **medido**: sem o
  segundo, inverter a comparação de classe em `silenciada_por_estado` atravessa a suíte
  inteira viva.
- **Um caso com DUAS entregas**, o único da suíte: `FEATURE-001` congelada com o gate aberto
  e `FEATURE-002` **aberta** com o gate aberto. A isenção por estado é **por entrega**, e
  sem este caso o casamento de prefixo de caminho nunca é exercitado de forma
  discriminativa — esvaziar aquela guarda silenciaria a entrega aberta junto com a
  congelada e atravessaria a suíte inteira. Também **medido** por mutation, não deduzido.
- `framework/lint/selftest-artifacts.py`: `--fixtures` passa a aceitar o **pai**
  (`fixtures/rules`) e descobrir cada família por `MANIFEST.json` presente. Enumerar as
  famílias no chamador seria família nova que ninguém acrescenta — e que não roda sem a
  ausência aparecer em lugar nenhum.
- `fixtures/walking-skeleton/`: ganha **spec, contract check e task card reais**, dos
  templates desta versão. O estágio de planejamento **deixou de ser fingido**, e é isso que
  faz a linha `fecha em: F4` desaparecer do `GAPS.md`. `gate1_approved` fica em `false` de
  propósito: a travessia passou pela sala de espera sem a aprovação, e o achado que isso
  produziria é silenciado **só** porque a entrega está `closed`.
- `docs/decisions/DEC-004-crescimento-aditivo-do-schema-de-planejamento.md`: por que o
  crescimento é `fundacional-aditivo` e não `fundacional`; por que a `schema_version`
  **permanece** `1.0`; e por que `gate1_approved` entra agora mesmo sem ninguém que o
  escreva.
- `framework/agent/delivery-router.md`: o caminho L3 completo, e a distinção entre as **duas
  paradas** — "nível acima do instalado" (o artefato não existe) e "gate pendente" (o
  artefato existe e falta a decisão humana). Confundi-las faz o agente reportar errado.
- `framework/agent/context-loading-policy.md`: entradas "Planejar Level 3" (carregamento
  **em etapas**, template da etapa que não começou não é carregado) e "Revisar spec"
  (**nunca código** — abrir o código troca a pergunta de "o requisito está certo?" para "a
  implementação é viável?", e o requisito ruim atravessa a revisão sem ninguém tê-lo lido
  como requisito).
- `framework/agent/level-policy.md`: a seção do Level 3 passa de "artefatos criados na F4"
  para o fluxo real, em 8 passos nomeando skill e template de cada um.
- `framework/agent/registry.md`: a unicidade de `REQ-` dentro da entrega deixa de ser só
  regra escrita e passa a ser **verificada** (`spec-req-ids`), e o fechamento
  requisito ↔ task também (`spec-traceability`). Mais três enums delegados novos e a
  descrição das três regras de progressão.
- `framework/commands/plan-delivery.md` e `framework/commands/slice-tasks.md`.
- `harness/scenarios/H-07` a `H-11`: dois de spec (caminho principal e padrão **Indesejado**),
  dois de contract check (**par de controle** `aditiva` × `breaking`, que verifica que a
  seção opcional é **deletada** em vez de fabricada) e um de **anti-cerimônia** (Level 1 não
  gera spec — veredito `sem-artefato`).

### `checks/mutation.sh` ganha `--shard`, e o piso continua global

A medição cresceu com o catálogo — 109×103 mutantes × casos na `v0.3.0`, 148×182 na
`v0.4.0`, **187×250** agora — e passou de **14 min** na máquina local. A CI é mais lenta, e
o job de 5 passos da `v0.4.0` já levava 9 min 19 s.

**A saída óbvia era amostrar mutantes, e ela é a errada.** Os dois furos que esta entrega
achou vinham de `guarda-esvaziada:linha-363` e `comparacao-invertida-igual:linha-363` —
**trocas de guarda e de comparação**, não `achado-removido`. Qualquer amostragem que
privilegiasse a família óbvia teria perdido exatamente os dois defeitos que importavam.
Shardar mantém a medição **completa** e divide só o tempo.

| Modo | O que faz |
|---|---|
| `mutation.sh` | medição completa, com veredito de piso. **Inalterado** |
| `mutation.sh --shard I/N --out DIR` | roda a fatia e **grava a contagem bruta**. NÃO emite veredito de piso |
| `mutation.sh --aggregate DIR` | soma as fatias e **decide o piso**. É o único que decide |
| `mutation.sh --selftest` | prova que o agregador morde: 20 casos, < 1 s |

**O piso é global, e só o `--aggregate` o afere.** Fatia que compara a própria taxa com o
piso é um gate **diferente** do declarado, e nesta árvore a diferença é visível: a fatia 1
fecha em **100%** e a fatia 3 em **93,6%**, com o total em **97,3%**.

**A fatia é round-robin, não bloco contíguo.** O gerador emite os mutantes agrupados por
família; em blocos, uma fatia inteira seria de uma família só e a sua lista de vivos
enganaria quem a lê. A partição foi verificada exata — nenhum mutante perdido ou repetido —
para `N` = 1, 2, 3, 4, 5, 8 e 190, inclusive `N` maior que o número de mutantes.

**O agregador é fail-closed, e o motivo é concreto: medição incompleta parece MELHOR, não
pior.** Apagando a fatia 3 desta árvore — a que carrega 3 dos 5 vivos — a soma das outras
três lê **98,6%**, *acima* da verdade e acima do piso. Por isso fatia ausente, repetida,
discordante de `N`, discordante do piso, com total zero, com a lista de vivos que não fecha
com a contagem, ou ilegível é **FAIL**, nunca "medição parcial". Cada um desses ramos tem
caso falsificante em `--selftest`, aferido por exit code — fail-closed afirmado em
comentário é fail-closed não verificado.

`.github/workflows/ci.yml` passa de **um** job para **três**: `gates` (os outros quatro
executores mais o `--selftest` do agregador), `mutation` (matriz de 4 fatias,
`fail-fast: false`) e `mutation-aggregate` (o veredito, com `if: !cancelled()` para que uma
fatia vermelha produza o diagnóstico "fatia AUSENTE" em vez de ser pulada). **O job
`mutation-aggregate` tem de entrar nos checks obrigatórios da proteção de branch** — exigir
só `gates` deixaria o piso fora da proteção.

### Os cinco mutantes vivos, nominalmente

`checks/mutation.sh` deixou **5 de 187** vivos, e cada um tem o motivo escrito aqui em vez
de ser apresentado como "a suíte está completa". Nenhum deles é regra desta fase sem caso.

| Mutante | Por que sobrevive |
|---|---|
| `True-virou-False:linha-354` | a troca cai **dentro de uma docstring** (`"""True quando o achado é dispensado..."""`). Equivalente de verdade: mutar prosa não muda comportamento |
| `or-virou-and:linha-703` | `valor.strip() or "(vazio)"` → `and`. Muda **só o texto** da mensagem quando o valor não é vazio, e o fragmento asseverado é a parte estável da frase. Equivalente cosmético |
| `achado-removido:linha-599` | exige `.ai/deliveries/` **ilegível**, e `chmod 000` não produz isso quando o processo roda como root — que é como a CI roda. **Herdado da `v0.4.0`**, mesmo motivo |
| `achado-removido:linha-1086` | o `except ValueError` genérico de `ler_estado`, alcançável só por um `ValueError` que **não** é `JSONDecodeError`. Com `json.loads` não há entrada que chegue lá: ramo defensivo |
| `achado-removido:linha-2151` | o achado interno de `protegido()`, que só dispara se uma regra **levantar exceção** — e o motor é construído para não levantar. **Herdado da `v0.4.0`** |

**Dois mutantes que estavam vivos foram mortos por fixture nova, e nos dois casos a
medição achou o furo antes de qualquer raciocínio:**

1. esvaziar a guarda de **casamento de prefixo** em `silenciada_por_estado` atravessava a
   suíte inteira, porque **nenhum caso tinha duas entregas**. A isenção por estado é *por
   entrega*, e com uma entrega só o prefixo nunca é exercitado de forma discriminativa. O
   caso novo põe `FEATURE-001` congelada ao lado de `FEATURE-002` aberta, as duas com o
   gate aberto, e exige que só a segunda seja acusada;
2. inverter a comparação de **classe de isenção** também atravessava, porque faltava o
   segundo lado do par de controle — a entrega `frozen` com spec de `REQ` duplicado, que
   prova que achado de **integridade** sobrevive ao `final_status`.

### Falso-positivo evitado por construção

**O cabeçalho de tabela é identificado por POSIÇÃO, nunca pelo texto da célula.** A
primeira linha de cada tabela markdown é descartada como cabeçalho, e a regra não pergunta
se a célula diz `REQ` ou `Consumer`.

A alternativa — reconhecer o cabeçalho pelo rótulo — produziria falso-positivo sobre
mudança **cosmética**: uma rastreabilidade com `| Requisito | Tarefa | ... |` viraria uma
linha de dado, e `spec-traceability` acusaria "um requisito chamado *Requisito* que ninguém
declarou". Falso-positivo é o que ensina o time a desligar o lint, e esse apareceria sobre
um artefato correto que só renomeou uma coluna. Há caso legítimo em disco para as duas
tabelas, com a coluna renomeada.

### Limites declarados, não fingidos como cobertura

- **As regras de spec não cobrem toda seção `(OBRIGATÓRIA)` do template.** `Objetivo`,
  `Premissas` e `Fora de escopo` não têm regra nesta versão: spec sem "Fora de escopo" passa
  no lint. Declarado em `rules.yaml` (`limite_declarado_spec_secoes`).
- **`spec-ears-format` verifica forma, nunca semântica.** "O sistema DEVE fazer tudo" passa.
  Distinguir requisito bom de requisito ruim não é decidível por regra, e fingir que é
  produziria um gate que aprova prosa vazia com aparência de verificação.
- **`spec-line-budget` não morde em Level 4 e 5**: esta versão não declara teto para esses
  níveis, e inventar um aqui seria regra sem dono. Morde em Level 3 e em nível
  indeterminado (fail-closed).
- **`task-card-exists` morde a partir do Level 2.** Level 1 não gera artefato durável
  nenhum, e exigir card ali contradiria o princípio anti-cerimônia.
- **`tasks-parallel-disjoint` trata como paralelas duas tasks sem dependência declarada em
  nenhum dos dois lugares** (`blocked_by` do estado e seção `Dependências` do card). É
  intencional: dependência não declarada é dependência que o merge descobre.
- **Quatro chaves de `artifacts{}` não têm leitor: `classification` (herdada da `v0.4.0`),
  `clarification`, `contract_check` e `task_slicing`.** Escrever `done` nelas não satisfaz
  gate nenhum. Os guards leem o par booleano de `planning{}`, que é o que tem regra. As
  chaves existem porque as skills as escrevem e porque `not_required` é como a decisão de
  **não gerar** um artefato sobrevive à sessão. Declarado em
  `framework/templates/delivery-state.md`, seção "`artifacts{}` — quem lê cada chave".
- **O cruzamento do checklist do card com `definition_of_ready` do estado NÃO existe nesta
  versão.** O guard `TASKING -> READY_FOR_IMPLEMENTATION` verifica a **existência** do
  arquivo, e o item `- [ ] checkpoints obrigatórios aprovados` fica desmarcado num card cuja
  task declara `definition_of_ready: done`. A contradição é visível e está aqui em vez de
  escondida.

## v0.4.0 — 2026-12-03

Classificação: `aditiva`

**Memória entre sessões, e pré-condições verificáveis de avanço.** O framework ganha um
artefato de estado por entrega, uma máquina de estados com guards declarados, e um conjunto
de regras que **recusa estado malformado em vez de passar calado**. A partir daqui o
repositório filho responde a "onde paramos?".

O princípio que organiza a entrega: **quem escreve o estado é o agente que é avaliado por
ele.** Todo campo do artefato é uma declaração do avaliado sobre si mesmo. Daí as três
consequências que governam o verificador — forma não compreendida é **erro**, nunca ausência
de achado; campo ausente que dispensaria um gate conta como **presente e obrigatório**; e
valor fora do enum **não** concede a isenção que o valor canônico concederia.

### Números medidos

Todos executados nesta árvore, lidos por exit code. Nenhum estimado.

- regras no catálogo: **26** (16 + **10 novas**) · todas com `executado_por` · **0** com
  `severity: erro` sem executor;
- tabela `RULES` do motor: **26**, em sincronia bidirecional com o catálogo, agora também
  na classe de isenção;
- classe de isenção: **progressão 0 · integridade 26** — nenhuma regra desta versão é de
  progressão, e isso está declarado em vez de fingido;
- suíte adversarial: **182 casos** (103 + **79 novos**) — 131 falsificantes + 51 legítimos;
  **48** deles vêm dos artefatos em disco de `fixtures/rules/state/`; **0** regras sem caso
  falsificante e **0** sem caso legítimo;
- mutation: **137/148 mortos = 92,6%** · piso declarado **85%** (era 80%);
- estados declarados: **18** · arestas com situação declarada: **21** — **10 ativas** e
  **11 pendentes de fase futura**, cada uma nomeando a fase;
- campos no esqueleto do estado: **18** no topo, **nenhum** sem regra que o leia;
- checks de auto-consistência do repositório central: **8** (era 7);
- `checks/install-fixture.sh`: **8 passos** (era 7);
- `checks/walking-skeleton.sh`: **7 passos** · **15/18** estados visitados pela cadeia e
  **3** justificados como ramo alternativo · **8 lacunas** no `GAPS.md` (F4 1 · F5 1 ·
  F6 4 · F8 2);
- cenários de harness: **6** (`H-01` a `H-06`). A medição do harness **não foi executada**:
  depende de rodar um modelo, e isso é manual. O executor foi exercitado com outputs
  sintéticos, nos dois ramos do veredito `estado`.

### Entregáveis

- `framework/templates/delivery-state.md`: documentação do estado mais o **esqueleto JSON
  canônico**, que é a **fonte única dos enums** dos campos que declara (`status`,
  `tasks.*.status`, `risk`, `artifacts.*`, `definition_of_ready`). O motor os extrai com
  `json.loads` e `split("|")`, nunca com regex. A instância é
  `.ai/deliveries/<delivery-id>/delivery-state.json` — **exatamente um** caminho.
- `framework/agent/state-machine.md`: os 18 estados, as 21 arestas com pré-condição, e os
  marcadores `[ativo]` / `[pendente: F<N>]`. **Nenhum guard é declarado ativo sem executor
  que o verifique**, e os pendentes nomeiam a fase que os fecha. Mais as seções de estados
  `BLOCKED_BY_*` (três, porque a **saída** de cada um é diferente), visibilidade de bloqueio
  (issue com `gh`, AVISO explícito sem ele) e escrita multi-dev (o estado é escrito **só** na
  branch da entrega, nos pontos de integração).
- **Dez regras novas**, todas `contrato_novo` e todas de classe de isenção `integridade`:
  `state-form-comprehensible`, `state-required-fields`, `state-status-enum`,
  `state-level-valid`, `state-final-status-enum`, `state-final-status-coherent`,
  `state-schema-current`, `state-canonical-location`, `task-status-enum`,
  `state-transition-registered`.
- **Leitor único do estado** em `check-artifacts.py`, com três travas vindas de defeito
  medido: `object_pairs_hook` que **acusa chave duplicada** (`json.load` sozinho fica com a
  última em silêncio — a trava existiu, foi perdida numa troca de formato sob a premissa
  escrita no código de que "JSON a torna desnecessária", e teve de ser restaurada);
  `parse_constant` que **recusa** `NaN`, `Infinity` e `-Infinity`; e validação de **forma
  antes de conteúdo** (na origem, `"CHK-001": "pending"` deixava o container não-vazio e a
  lista de obrigatórios vazia, e **seis regras silenciavam de uma vez**).
- **Isenção por estado da entrega, em duas classes.** `progressao` silencia em entrega
  `closed`/`frozen`; `integridade` **nunca** silencia; **ausência de declaração significa
  `integridade`** (default fail-closed). E a regra que fecha o buraco: **`status` e `level`
  são validados ANTES de qualquer avaliação de isenção** — na origem, com
  `final_status: frozen`, um `status: "LIXO"` e um `level: 99` passavam.
- **Varredura abrangente**: o lint encontra o estado em qualquer profundidade sob
  `.ai/deliveries/**` e emite achado de **lugar errado** nomeando o caminho. Entrada que
  **casa com o nome** do estado entra no alvo mesmo sendo diretório — filtrar por
  `isfile` seria fail-open. Diretório com prefixo `_` é não-entrega **nos dois lados**,
  lint e instalador.
- `framework/metrics/verify.sh`: **camada 1, e só a camada 1.** `from[N] == to[N-1]`,
  timestamps estritamente crescentes, `from != to`, último `to` igual ao `status`, cadeia
  vazia com status avançado, e `source` em toda entrada de `usage_log`. As camadas 2 (âncora
  externa via `gh`) e 3 (imutabilidade do arquivo morto) estão nomeadas como
  **inexistentes** — na origem as camadas 2 e 2b deste mesmo script são código morto que faz
  `grep` em sintaxe YAML sobre um arquivo JSON, com uma regra `severity: erro` delegando para
  elas. A versão vigente do schema é **lida da constante do motor**, não redeclarada aqui.
- `framework/lint/validate.sh`: passa a **invocar** o `verify.sh` para cada estado
  encontrado. Na origem **nada** o invocava no repositório filho: a delegação apontava para
  um script que nenhum gate corria.
- `framework/skills/resume-delivery.md` e `framework/commands/resume-delivery.md`: a
  retomada lê **apenas** o estado e nomeia o próximo passo a partir de `next_action`,
  literalmente. Não re-planeja, não transiciona, não preenche `next_action` ausente.
- `framework/agent/delivery-router.md`: quarta intenção, **retomar entrega**, com a regra de
  desempate contra `implementar` — as duas compartilham a palavra "continue", e o desempate
  é **o objeto da frase**, não o verbo. Ambíguo resolve para retomar, que é a escolha mais
  barata de desfazer.
- `fixtures/rules/state/`: **48 casos** de artefato de estado em disco, com `MANIFEST.json`
  declarando para cada um a regra e o **fragmento da mensagem** esperado. Carregados pela
  suíte com `--fixtures`, que o check 6 e o `mutation.sh` passam **explicitamente**: a
  ausência do diretório é erro, não "sem casos".
- `fixtures/walking-skeleton/` + `checks/walking-skeleton.sh`: a **prova de composição**.
  Uma entrega Level 3 atravessa `NEW → DONE` usando a versão mais degenerada possível de
  cada estágio que ainda não existe, e o executor verifica em 7 passos: a camada 1 morde nos
  falsificantes de cadeia, a cadeia do esqueleto passa, todo estado é visitado **ou**
  justificado, nenhum guard ativo é violado, cada guard pendente atravessado vira linha no
  `GAPS.md`, o motor produz **zero** achado de regra existente, e `grep walking-skeleton` em
  `framework/` é **vazio**.
- `docs/decisions/DEC-003-estado-json-e-tolerancia.md`: estado em JSON com `json.load`;
  dependência externa de parser **rejeitada** (trocaria correção de código por problema de
  distribuição num framework que instala copiando arquivos); tolerância com eixo no **estado
  da entrega**, não na idade do schema; piso `1.0` sem migração.
- `framework/agent/registry.md`: enum `delivery_final_status`, a tabela de tolerância por
  estado da entrega, as duas classes de isenção com a ordem de validação, e a tabela de
  enums delegados apontando para o **esqueleto JSON** do template.
- `framework/lint/validate-source.sh`: **check 1 reescrito** — confronta a versão vigente do
  schema nos **três** lugares que podem declará-la (constante do motor, esqueleto do
  template, registry) e confronta as constantes de enum do motor com o esqueleto, campo por
  campo. **Check 8 novo** — a lista de estados da máquina e o enum `status` do esqueleto são
  idênticos **e na mesma ordem**, toda aresta nomeia estados existentes, e toda aresta
  declara `[ativo]` ou `[pendente: F<N>]`. **Check 5** ganha o item `5l`: classe de isenção
  confrontada catálogo × motor.
- `harness/scenarios/H-06.md` e a forma de veredito `estado` em `harness/run.sh`: o primeiro
  cenário cujo artefato alvo é **dado estruturado**, e o primeiro em que **dois**
  verificadores decidem o veredito. Aprovar por um só deixaria passar metade do artefato — e
  é a metade que o agente escreve sobre si mesmo.
- `install.sh`: o guard de entrega ativa passa a varrer `.ai/deliveries/**` e a **bloquear
  estado em formato não-JSON**, com o caminho nomeado. `framework/metrics` entra na lista
  normativa de caminhos FRAMEWORK, nos dois lados (MANIFEST e instalador).
- `checks/install-fixture.sh`: **passo 7 novo** — estado em `delivery-state.md` bloqueia
  **nos dois lados**, e as duas metades são aferidas por exit code. Na origem isso era aviso
  no instalador e **silêncio no lint**: uma entrega que o lint não lia e sobre a qual dizia
  OK.

### Alvo estreitado: `delivery-json-shape`

`delivery-state.json` saiu do alvo de `delivery-json-shape` e passou a ser governado pelas
regras `state-*`, que têm leitor próprio. Avaliá-lo pelos dois caminhos produziria duas
regras dizendo a mesma coisa sobre o mesmo arquivo, em dois lugares do motor — e a trava
mais perigosa é a que existe em dois lugares e concorda em nenhum. O limite está declarado
em `rules.yaml`.

### Sobreposição declarada com o `verify.sh`

A asserção "último `to` == `status`" existe em **dois** executores: na regra
`state-transition-registered` e na camada 1 do `verify.sh`. A duplicação é deliberada, é
**única** e está declarada em `rules.yaml`: o motor roda com `--root` fora do `validate.sh`
(harness, esqueleto de composição), e nessas execuções o `verify.sh` não corre. A
**integridade da cadeia** — encadeamento, timestamps, `from != to` — é propriedade exclusiva
do `verify.sh` e não é reimplementada no motor.

### Onze mutantes vivos, nominalmente

Com o motivo de cada um, porque taxa sem lista nominal é taxa que esconde:

- **cinco** (`linha-261`, `266`, `270`, `271`, `272`) estão em `silenciada_por_estado`: um é
  texto de docstring, e os outros quatro ficam no ramo de **classe `progressao`**, que
  **nenhuma regra desta versão usa**. O ramo é inerte por construção até a primeira regra de
  progressão existir — e isso está declarado em `rules.yaml`, não escondido;
- **um** (`achado-removido:linha-982`) é o `except ValueError` que vem **depois** do
  `except json.JSONDecodeError`: cinto de segurança para uma exceção que `json.loads` não
  levanta na prática;
- **um** (`achado-removido:linha-1391`) é a falha interna do próprio verificador em
  `protegido`: produzi-la de propósito exigiria quebrar o motor, que é o que o mutante já
  faz;
- **um** (`achado-removido:linha-495`) exige `.ai/deliveries/` ilegível, que `chmod 000` não
  produz quando a CI roda como root — equivalente verdadeiro, herdado da `v0.3.0`;
- **três** (`or-virou-and:linha-599` e as duas inversões de comparação no mesmo trecho) são
  o fallback cosmético `or "(vazio)"` em mensagem de achado, herdados da `v0.3.0`.

### Limites declarados nesta entrega

1. **Guard ativo de aresta não atravessada tem predicado escrito e NÃO exercitado.** O
   `checks/walking-skeleton.sh` imprime a lista nominal desses quatro guards em vez de fingir
   cobertura: `CLASSIFIED -> READY_FOR_IMPLEMENTATION`,
   `VERIFYING_TASK -> READY_FOR_IMPLEMENTATION`, `VERIFYING_TASK -> BLOCKED_BY_REGRESSION` e
   `BLOCKED_BY_REGRESSION -> VERIFYING_TASK`.
2. **A existência do `delivery-state.json` não é regra do motor.** Para L1/L2 o estado é
   opcional e para L3+ é obrigatório, mas o nível só é conhecido a partir de um estado ou de
   uma classificação: exigir o arquivo reprovaria toda entrega L2 legítima. A trava de L3+ é
   o guard de transição.
3. **A versão vigente do schema aparece em três arquivos** — motor, esqueleto do template e
   registry — e os três são confrontados pelo check 1. Três declarações confrontadas é
   diferente de três declarações livres, mas continua sendo três: o dia em que o check 1
   deixar de rodar, o drift volta.
4. **Os enums de `prs.*.status`, `human_checkpoints.*.status` e `follow_ups.*.status` não
   existem em lugar nenhum** nesta versão, nem no registry. Cada um chega **junto com o seu
   campo**, na fase que cria a regra que o lê.

## v0.3.0 — 2026-12-03

Classificação: `aditiva`

Aparato de enforcement, construído **antes** de existir governança para proteger. O
framework deixa de depender de prosa que descreve travas e passa a ter travas que correm:
um catálogo de regras que não pode mentir, um motor que as executa em código, uma suíte
adversarial que prova cada trava com um artefato falsificante, e uma medição de quão furada
a suíte está.

Nenhuma regra de negócio nova entra aqui. Esta entrega adiciona a **máquina** e a aplica
aos dois artefatos que já existiam (`task-card`, `implementation-report`) mais os arquivos
de convenção do filho (`.ai/context/`, `AGENTS.md`).

### Números medidos

Todos executados nesta árvore, lidos por exit code. Nenhum estimado.

- regras no catálogo: **16** · todas com `executado_por` · **0** com `severity: erro` sem
  executor;
- tabela `RULES` do motor: **16**, em sincronia bidirecional com o catálogo;
- suíte adversarial: **103 casos** — 75 falsificantes + 28 legítimos; **0** regras sem caso
  falsificante e **0** sem caso legítimo;
- mutation: **104/109 mortos = 95,4%** · piso declarado 80%;
- cenários de harness: **5** (H-01 a H-05). A medição do harness **não foi executada**:
  depende de rodar um modelo, e isso é manual. O executor foi exercitado com outputs
  sintéticos, em caminho feliz e em caminho de falha;
- checks de auto-consistência do repositório central: **7**.

### Entregáveis

- `framework/lint/rules.yaml`: catálogo declarativo das 16 regras, com `target`, `check`,
  `severity`, `executado_por` e `classe`. **`executado_por` ausente significa que a regra é
  DECLARATIVA** e nunca pode ser citada como gate. A regra constitucional da entrega está
  no cabeçalho e é verificada pelo check 5: **não existe regra com `severity: erro` e sem
  `executado_por`**. Na v7.0.0 do framework de origem existem 7 regras nessa combinação —
  apresentam-se como gate e não correm; é a classe de defeito mais longeva da linhagem, e
  agora é impossível de taguear.
- `framework/lint/check-artifacts.py`: o motor. Tabela `RULES` no topo como lista canônica,
  exposta por `--print-rules`. `--severity` governa **somente** as classes `portada` e
  `portada_aviso`; `contrato_novo` nasce e permanece em `erro`. `--root` roda contra outra
  árvore. Achado é tupla `(regra, caminho, mensagem, severidade)` numa lista única,
  ordenada, e a mensagem **nomeia o que está errado e onde** — a suíte faz assert por
  fragmento, então mensagem genérica quebra a suíte.
- `framework/lint/selftest-artifacts.py`: suíte adversarial. Assert por **id da regra E
  fragmento da mensagem**, nunca só pelo id — assert só por id mascara regra que reprova
  por outro motivo. Dois tipos de caso obrigatórios por regra (falsificante e legítimo), e
  a suíte **falha** se alguma regra da tabela `RULES` ficar sem um dos dois. O exit code do
  motor é aferido caso a caso: sem isso, um motor cujo `main()` sempre devolve 0 sobrevive
  à suíte inteira.
- `framework/lint/validate.sh`: ganha `SEVERIDADE_PORTADAS` (valor inicial `aviso`) e passa
  a invocar o motor nos dois modos, entregando a ele a severidade de classe REPOSITÓRIO.
  **Três regras que viviam em bash foram removidas** — marcadores do `AGENTS.md`, arquivos
  do framework em `.ai/`, `*.summary.md` em `.ai/context/` — porque agora vivem no motor.
  Duas cópias da mesma regra em linguagens diferentes driftam, e a trava mais perigosa é a
  que existe em dois lugares e concorda em nenhum.
- `framework/lint/validate-source.sh`: checks 5, 6 e 7. O 5 confronta catálogo × motor nos
  dois sentidos e recusa oito combinações desonestas, a regra constitucional entre elas; o
  6 exige a suíte verde **e cobertura por regra**, obtida da saída estruturada; o 7 executa
  o ritual de release — `breaking` sem bump MAIOR reprova, e toda `DEC-NNN` citada em
  **qualquer** arquivo do repositório precisa ter arquivo em `docs/decisions/`.
- `harness/`: cinco cenários (`H-01` a `H-05`) com artefato alvo, enunciado literal e
  critérios; `run.sh` com o cálculo e o veredito; `README.md` com o protocolo de 5
  execuções, alvo >= 4/5 e a regra de que regressão de taxa bloqueia release. `H-03` é o
  cenário em que **produzir o artefato é o defeito** — sem ele a taxa agregada recompensa
  cerimônia.
- `checks/mutation.sh`: mutation testing caseiro. Mutações mecânicas e deterministas,
  localizadas por `ast` onde a estrutura importa. Emite `mortos/total`, a taxa e a **lista
  nominal dos vivos com a mutação aplicada**, e reprova abaixo do piso.
- `framework/examples/exemplar-conforme/`: a terceira peça da regra de ouro. Fragmento de
  repositório filho que passa o motor com **zero achados** em `--severity erro`,
  verificado pelo check 6. Não é instalado no filho.
- `docs/decisions/DEC-002-rampa-de-severidade.md`: regra portada nasce em `aviso`; a
  promoção a `erro` depende de **gatilho de evidência**, não de versão anunciada; regra de
  contrato novo nasce em `erro`. Consequência negativa aceita e declarada: durante a rampa
  uma entrega pode fechar com não-conformidade de regra `portada` e só ser reprovada depois
  da promoção.
- `EVOLUTION.md`: o ritual passa a **nomear o executor de cada passo**, numa tabela. O
  passo 5 (tag publicada nunca é movida) é marcado como **sem executor possível** em vez de
  listado junto com os outros como se fosse verificado. Entram também a regra de push
  atômico de branch e tag, e a isenção declarada do `HANDOFF.md`.
- `.github/workflows/ci.yml`: quatro passos separados, sem `|| true` — validate-source,
  suíte adversarial, mutation, install-fixture.

### Defeitos encontrados pela própria suíte, durante a construção

- **Fail-open na descoberta de alvos.** `arquivos_em()` filtrava por `os.path.isfile`, então
  um diretório chamado `task-card-TASK-009.md` **desaparecia do alvo** e o motor devolvia
  "ausência de achado" sobre um caminho que se apresenta como artefato. Dois casos novos
  acusaram; a correção move a decisão de legibilidade para o leitor, e entrada ilegível
  passa a ser achado com id próprio.
- **Dezesseis furos na suíte, achados pela medição de mutação.** A primeira medição deu
  **80,7% (88/109)**, com oito remoções de chamada de `achado(...)` sobrevivendo — e essas
  são justamente as mutações obrigatórias da medição. Cada mutante vivo nomeou um furo com
  endereço, e 14 casos novos levaram a taxa a **95,4%**. Nenhum mutante foi retirado da
  geração para melhorar o número.

### Cinco mutantes seguem vivos, nominalmente

Declarados em vez de escondidos atrás da taxa agregada:

| mutante | por que sobrevive |
|---|---|
| `achado-removido` em `diretorios_de_entrega` | exige `.ai/deliveries/` ilegível. `chmod 000` não serve: não bloqueia root, e a CI roda como root |
| `achado-removido` em `protegido()` | é a rede de fail-closed para defeito interno do motor. Para matá-la é preciso injetar um defeito que hoje não existe |
| `or-virou-and` em interpolação de mensagem | o lado falsy é inalcançável: `itens_lista()` nunca devolve item vazio |
| `add_help=True` → `False` | afeta apenas `--help`, que nenhum caso exercita |
| `ensure_ascii=False` → `True` | **equivalente de verdade**: `json.loads` devolve o mesmo dado |

### Decisão de distribuição

`check-artifacts.py`, `rules.yaml` e `selftest-artifacts.py` **são** instalados no filho
(vão para `.ai/lint/`), porque o consumidor precisa poder verificar os próprios artefatos e
conferir que o motor que recebeu está íntegro. `validate-source.sh` continua excluído: ele
verifica o repositório central e não tem alvo no filho. O mapeamento
`framework/<p> → .ai/<p>`, a lista normativa de caminhos e as três classes de propriedade
seguem **intactos** — nenhum caminho novo entra na lista, porque `framework/lint` já estava
nela desde a `v0.1.0`.

### Nível de mudança

`fundacional-aditivo`, com decision-log (`DEC-002`) e bump **MENOR**. O que entra na
fundação é aditivo e não altera nem remove contrato existente: a `schema_version` vigente,
os esquemas de ID, o mapeamento do MANIFEST e as classes de propriedade ficam como estavam.

`MANIFEST.md` recebeu **uma** mudança, de nível `trivial`: `harness/` passa a ser citado na
enumeração ilustrativa dos diretórios que pertencem ao repositório central. A regra que
decide a exclusão é a frase "nada fora de `framework/` é instalado", que já cobria
`harness/` sem alteração nenhuma. O conteúdo **normativo** do arquivo — o mapeamento
`framework/<p> → .ai/<p>`, a lista normativa de caminhos e as três classes de propriedade —
está intacto, e por isso a mudança não é `fundacional`. O mesmo raciocínio da `v0.2.0`:
o que a enumeração faz é impedir que um diretório de topo novo fique sem menção.

O **check 1** teve o eixo da sua condição de ausência corrigido, e isso é correção de
defeito latente, não mudança de contrato: ele ancorava a "ausência declarada" na
**existência do arquivo** do verificador, e passa a ancorá-la na **existência da constante
`SCHEMA_VERSION`**. Sem a correção, criar o motor de lint sem antecipar o estado da entrega
— que é o que esta fase determina — reprovaria o check 1. O defeito que ele guarda segue
inteiro: a constante e o `schema_version` do template continuam obrigados a aparecer
**juntos**, e a ausência de só um é FAIL.

## v0.2.1 — 2026-12-03

Classificação: `compatível`

Correção do gate de CI. A primeira execução real do `ci.yml` reprovou nos dois runs com
`check 4: tag git <v> é leve (não anotada)`, sobre tags que são **anotadas** no remoto e
no clone local. Era defeito do ambiente de CI e da forma de medir, não do repositório — e
é o primeiro achado que só aparece com a CI rodando de verdade, o que valida a decisão de
a F0 ter exigido CI antes de qualquer comportamento de agente.

- `.github/workflows/ci.yml`: passo novo `git fetch --tags --force origin` **antes** de
  qualquer gate. A ação de checkout materializa tag anotada como leve, e sem o fetch
  autoritativo o check 4 reprova por artefato do ambiente.
- `framework/lint/validate-source.sh` check 4: a distinção anotada/leve passa a ser lida
  com `git for-each-ref --format=%(objecttype)`, que consulta o tipo do objeto direto no
  ref store, em vez de `git cat-file -t`, que passa por resolução de revisão. Ref
  inexistente passa a ser saída vazia tratada explicitamente, nunca confundida com erro
  de execução.
- A mensagem do achado agora nomeia a hipótese de ambiente e o remédio, para que o
  operador distinga "o repositório está errado" de "o checkout mentiu". Trava que acusa
  sem dizer onde olhar consome o tempo de quem a lê.

Nenhum contrato muda: a regra do ritual continua exigindo tag anotada, e o check continua
reprovando tag genuinamente leve — verificado por mutação num clone com `git tag` simples.

## v0.2.0 — 2026-12-03

Classificação: `aditiva`

Núcleo usável: Level 1 e 2 ponta a ponta. O framework deixa de ser inerte e passa a
conduzir mudança pequena num repositório filho — e a **parar** diante de qualquer coisa
maior. A entrega central não é um template: é o roteador reconhecer o que não sabe tratar.

- `framework/agent/level-policy.md`: **fonte única** dos níveis 1 a 5 e do orçamento de
  diff por task, com o orçamento declarado como alerta (quebrar a task ou justificar) e a
  seção de escalada por operação com os sete gatilhos e a exceção do filtro simples.
- `framework/agent/delivery-router.md`: três intenções com gatilhos em linguagem natural
  (iniciar mudança, implementar, verificar), a regra de segurança de que "vou implementar
  X" não autoriza codar, o fallback obrigatório de intenção não mapeada e a parada por
  nível acima do instalado.
- `framework/agent/context-loading-policy.md`: conjunto sempre carregado, conjunto por
  intenção, `.ai/context/` sob demanda por tema com leitura em dois tempos, lista do que
  nunca se carrega por padrão, a seção anti-bypass sobre propriedade do carregamento de
  skills e a regra de compactação.
- `framework/agent/operating-modes.md`: Router, Planner, Implementer e Verifier com suas
  fronteiras; os modos de fases posteriores declarados como ausentes.
- `framework/agent/quality-model.md`: critérios de aceitação e a distinção entre AI Review
  (triagem), PR Review (análise do diff) e Human Review (decisão de merge), com o que a
  revisão automática não substitui.
- `framework/agent/command-language.md`: atalhos naturais em PT-BR das três intenções,
  declarados como opcionais.
- `framework/skills/`: cinco skills por slug — `delivery-router`, `context-discovery`,
  `change-classification`, `scoped-implementation`, `verification` — com front-matter e as
  seções de objetivo, entrada mínima, protocolo, saída esperada e limites.
- `framework/templates/`: `classification.md`, `context-discovery.md`, `task-card.md` e
  `implementation-report.md`, com toda seção marcada `(OBRIGATÓRIA)` ou `(OPCIONAL — …)` e
  a regra de deletar seção opcional não aplicável em vez de escrever `N/A`.
- `framework/commands/`: `start-change.md`, `run-change.md`, `verify-change.md` —
  documentação de superfície para o humano, sem lógica.
- `fixtures/scenarios/`: cinco casos de comportamento versionados (S-01 a S-05) em JSON,
  com enunciado, artefatos exigidos e proibidos, asserções textuais e os limites de
  verificação declarados.
- `checks/anti-ceremony.sh`: primeira suíte de comportamento do framework — verifica o
  repositório **depois** da execução do cenário por um agente, e o resultado é o exit code.
- `MANIFEST.md` e `install.sh`: `framework/skills`, `framework/templates` e
  `framework/commands` entram na lista normativa de caminhos FRAMEWORK, nos dois lados.
  Nível de mudança: `normal`. O `MANIFEST.md` declara desde a `v0.1.0` que cada diretório
  previsto pelo layout "entra na lista normativa na fase que o cria": crescer a lista é o
  comportamento especificado, não mudança de fundação. O mapeamento `framework/<p> → .ai/<p>`
  e as três classes de propriedade seguem intactos.
- `install.sh`: `.ai/skills/local` passa a ser **preservado** através da sincronização do
  destino FRAMEWORK que o contém (`.ai/skills`). Sem isso, o upgrade apagaria conteúdo
  local de classe REPOSITÓRIO e o recriaria vazio, sem que o `git status` acusasse. Caso
  falsificante no passo 5 de `checks/install-fixture.sh`.
- `framework/lint/validate.sh --install-check`: passa a exigir `.ai/commands`, `.ai/skills`
  e `.ai/templates`.
- `stubs/AGENTS.stub.md`: o bloco gerenciado passa a citar os caminhos de runtime que agora
  existem, a regra de parada em Level 3+ e a proibição de auto-descoberta de skills.

Correções provocadas pelo gate de comportamento (os 5 cenários reprovaram 2 na primeira
execução, e o defeito estava no framework, não nos cenários):

- `framework/agent/delivery-router.md`: "toca contrato" virou a distinção entre contrato
  **puramente aditivo** (campo novo opcional, nada removido, renomeado ou retipado,
  semântica intacta → a rota de L1/L2 segue) e **não aditivo** (remoção, renomeação,
  mudança de tipo, campo obrigatório novo em entrada, e mudança de semântica sem mudança
  de assinatura → para em qualquer nível). Sem a distinção, o exemplo canônico de Level 2
  do `level-policy.md` era inalcançável e os níveis 1 e 2 não tinham caminho nenhum.
- `framework/agent/delivery-router.md`: a parada por nível acima do instalado nomeia
  **etapas**, e proíbe divisão em tasks, plano por arquivo e trecho de código, ainda que
  em prosa. Fatiar a entrega na mensagem de parada é executar o task slicing sem
  fronteira, sem orçamento de diff e sem verificação por task, e entrega ao humano um
  plano com aparência de revisado que gate nenhum olhou.
- `framework/agent/delivery-router.md`: o exemplo ilustrativo de intenção não mapeada
  deixou de ser o enunciado literal de um cenário versionado. Enunciado de cenário dentro
  do payload faz o agente reconhecer a string em vez de generalizar a regra, e o cenário
  passa sem provar nada.
- `framework/templates/task-card.md` e `implementation-report.md`: o **nome do arquivo da
  instância** passa a ser declarado no template. O verificador encontra esses artefatos por
  padrão de nome; instância fora do padrão existe em disco e é invisível ao lint, que é
  artefato presente com governança ausente e aparência de conformidade.

Adição além dos entregáveis da fase, registrada como tal:

- `checks/scenario-target.sh`: construtor repetível dos alvos de cenário. Monta o app
  sintético com código de verdade, **falha em voz alta se os comandos de verificação
  declarados não executarem**, instala o framework de um clone tagueado, preenche as
  seções locais à mão (o onboarding é de fase posterior) e gera uma cópia por cenário com
  o marcador de caso. A fase não o pede; sem ele o gate de comportamento é artesanal, e
  gate que ninguém consegue repetir do mesmo jeito apodrece.

Esta entrada não cita nenhum `DEC-NNN` e não carrega decision-log pendente. A preservação
de `.ai/skills/local` através da sincronização de `.ai/skills` implementa um contrato
**declarado** nas convenções do framework (classe mais específica vence, com lista de
preservação e caso falsificante obrigatórios), e não um mecanismo novo decidido aqui —
logo é nível `normal`, não `fundacional-aditivo`.

## v0.1.0 — 2026-11-30

Classificação: `aditiva`

Primeira versão. Fundação, distribuição e CI. O framework **instala e é inerte**:
nenhum comportamento de agente existe ainda, e isso é deliberado.

- `MANIFEST.md`: fonte única da distribuição — mapeamento `framework/<p> → .ai/<p>`,
  as três classes de propriedade de arquivo (FRAMEWORK / REPOSITÓRIO / HÍBRIDO), as
  exclusões do payload e a lista normativa de caminhos FRAMEWORK lida por verificador.
- `framework/agent/registry.md`: vocabulário fechado — esquemas de ID,
  `schema_version` vigente `"1.0"` com tolerância cujo eixo é o estado da entrega,
  enum `context_pattern_status` e a tabela de enums com proprietário delegado.
- `install.sh`: instalação e upgrade por-repo, com guard de entrega ativa, mecanismo de
  migração, sincronização dos caminhos FRAMEWORK, criação única dos caminhos
  REPOSITÓRIO, atualização cirúrgica do bloco `aisldc:managed` do `AGENTS.md`,
  `.ai/framework.lock` e install-check obrigatório no fim.
- `stubs/AGENTS.stub.md`, `stubs/context-stub.md`, `stubs/deliveries-README.md`:
  arquivos de convenção do repositório filho.
- `framework/lint/validate.sh --install-check`: verificação no consumidor, com
  severidade proporcional à classe de propriedade do arquivo.
- `framework/lint/validate-source.sh`: checks 1 a 4 de auto-consistência do
  repositório central (versão do schema, MANIFEST × `install.sh` bidirecional,
  marcador único, proveniência de versão).
- `.github/workflows/ci.yml`: CI em `push` e `pull_request`, sem `|| true`.
- `fixtures/repo-cobaia/` e `checks/install-fixture.sh`: alvo real de instalação e
  7 passos de verificação, incluindo idempotência, sobrevivência de arquivo local,
  guard de entrega ativa e marcador ausente.
- `EVOLUTION.md`: níveis de mudança e ritual de release.
- `docs/decisions/DEC-001-fundacao-e-versionamento.md`: primeira decisão registrada.
