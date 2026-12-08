# HANDOFF — retomada em sessão nova

> Andaime temporário de continuidade. NÃO é payload e NÃO é instalado.
> Apagar quando deixar de ser útil.

## Onde paramos

- **F0 concluída**, tag `v0.1.0` anotada, no remoto. Gate verde, com **uma** linha aberta
  (ver "Aberto" abaixo).
- **F1 concluída**, tag `v0.2.0` anotada. Gate de saída **verde, incluindo os 5 cenários
  de comportamento**, cada um executado numa sessão de agente limpa e conferido por
  `checks/anti-ceremony.sh` pelo exit code.
- **F2 concluída**, tag `v0.3.0` anotada, no remoto. Gate de saída verde e **reproduzido
  pela CI**, não só na máquina local: catálogo de 16 regras (todas com executor, zero com
  `severity: erro` sem executor), motor, suíte adversarial de 103 casos, mutation em
  **95,4%** (104/109), 5 cenários de harness e os checks 5, 6 e 7.

  **Uma linha do gate da F2 segue aberta:** a prova "CI visto vermelho" — ver "Aberto"
  abaixo.
- **F3 concluída**, tag `v0.4.0` anotada, no remoto. Commit `2a2de29` em `main`, empurrado
  com `git push --atomic origin main v0.4.0`. Gate de saída **verde inteiro na máquina
  local, com a tag existindo**: `validate-source.sh` 8/8 checks PASS (o check 4 lê
  `LATEST == topo do CHANGELOG == tag anotada: v0.4.0`), selftest 0 (182 casos), mutation 0
  (137/148 = 92,6%, piso 85%), install-fixture 0 (8 passos), walking-skeleton 0 (7 passos),
  e `validate.sh` em modo completo 0 contra um filho real montado por
  `checks/scenario-target.sh`.

  **Reproduzido pela CI**, não só na máquina local: os dois runs disparados pelo push
  atômico fecharam **success** (`47222676610` em `main` e `47222676000` na tag) — ver a
  tabela de âncoras externas, por id de run.
- **F4 concluída**, tag `v0.5.0` anotada, no remoto. Commit `88c9324` em `main`, empurrado
  com `git push --atomic origin main v0.5.0`. Gate de saída **verde inteiro na máquina
  local, com a tag existindo**: `validate-source.sh` 8/8 PASS (o check 4 lê
  `LATEST == topo do CHANGELOG == tag anotada: v0.5.0`), selftest 0 (250 casos),
  mutation 0 (182/187 = 97,3%, piso 85%), `mutation --selftest` 0 (20 casos),
  install-fixture 0 (8 passos), walking-skeleton 0 (7 passos), e `validate.sh` em modo
  completo 0 contra um filho real.

  **Reproduzido pela CI** com o `ci.yml` novo de **três** jobs: os dois runs do push atômico
  fecharam **success** com os **6 jobs** cada (`47330531181` em `main` e `47330531233` na
  tag). O `mutation-aggregate` da CI mediu **182/187 = 97,3%** com as mesmas quatro fatias
  (47/47 · 46/47 · 44/47 · 45/46) e a **mesma lista de 5 vivos** da medição local — três
  caminhos independentes no mesmo número.

  Conteúdo: 37 regras (26 + 11), 250 casos adversariais, 4 famílias de fixture em disco
  (116 casos), 11 cenários de harness, dois guards de `PLANNING` promovidos a `[ativo]`, a
  lacuna da F4 **fora** do `GAPS.md`, e `checks/mutation.sh` com
  `--shard`/`--aggregate`/`--selftest`.

- **F5 concluída**, tag `v0.6.0` anotada, no remoto. Commit `7b5ce22` em `main`, empurrado
  com `git push --atomic origin main v0.6.0`. Gate de saída **verde inteiro na máquina
  local, com a tag existindo**: `validate-source.sh` 8/8 PASS (o check 4 lê
  `LATEST == topo do CHANGELOG == tag anotada: v0.6.0`), selftest 0 (328 casos),
  mutation 0 (195/202 = 96,5%, piso 85%), `mutation --selftest` 0 (20 casos),
  install-fixture 0 (8 passos), walking-skeleton 0 (7 passos), e `validate.sh` em modo
  completo 0 contra um filho real **com o payload da `v0.6.0`** e uma entrega Level 4 com
  checkpoint aprovado.

  **Reproduzido pela CI**, não só na máquina local: os dois runs do push atômico fecharam
  **success** com os 6 jobs cada (`47379170092` em `main` e `47379170301` na tag). O
  `mutation-aggregate` da CI mediu **195/202 = 96,5%** com as mesmas quatro fatias
  (49/51 · 50/51 · 46/50 · 50/50) e a **mesma lista de 7 vivos** da medição local — três
  caminhos independentes no mesmo número.

  Conteúdo: 44 regras (37 + 7), 328 casos adversariais, 5 famílias de fixture em disco
  (124 casos), 15 cenários de harness, dois guards novos `[ativo]`
  (`WAITING_HUMAN_CHECKPOINT -> TASKING | BLOCKED`), a lacuna da F5 **fora** do `GAPS.md`,
  e `human_checkpoints{}` no esqueleto do estado.

  **Desvio de procedimento, declarado:** quem construiu esta fase também comitou e tagueou,
  a pedido explícito do dono. O `195/202` da tag foi medido pelo mesmo agente que escreveu
  o código medido — os logs das quatro fatias ficaram fora da árvore, e a medição completa
  é reprodutível com `bash checks/mutation.sh`.

- **F6 concluída, tag `v0.7.0` anotada. Commit `ad279ec` em `main`, ainda NÃO no remoto.**
  O procedimento desta tabela foi respeitado: **quem construiu não comitou e não tagueou** —
  o dono rodou o `commit`, a `tag` e o gate, e leu o exit code.

  Gate de saída **verde inteiro na máquina local, com a tag existindo**:
  `validate-source.sh` **8/8 PASS** (o check 4 lê
  `LATEST == topo do CHANGELOG == tag anotada: v0.7.0`), selftest 0 (**430 casos**, 134 de
  disco, 6 famílias de fixture), mutation 0 (**239/246 = 97,2%**, piso 85%, e os **7** vivos
  são os mesmos 7 da `v0.6.0` — nenhum mutante novo sobreviveu), `mutation --selftest` 0
  (20 casos), install-fixture 0 (8 passos), walking-skeleton 0 (7 passos), e `validate.sh`
  em modo completo **0 contra um filho real** montado por `checks/scenario-target.sh` — com
  o payload da `v0.7.0` **e** uma entrega Level 4 em fase de PR (`prs{}`,
  `verification_baseline{}`, os três artefatos de revisão em disco e a cadeia conferida pelo
  `verify.sh`).

  Conteúdo: **57** regras (44 + 13), 430 casos adversariais, 6 famílias de fixture em disco,
  **21** cenários de harness, **sete** guards novos `[ativo]` (as quatro arestas do estágio
  de PR mais três ramos novos), a metade que faltava no guard
  `TASKING -> READY_FOR_IMPLEMENTATION`, as **quatro** lacunas da F6 **fora** do `GAPS.md`, e
  `prs{}`, `verification_baseline{}` e `regressions_detected[]` no esqueleto do estado.

  **Reproduzido pela CI**, não só na máquina local. O push foi atômico
  (`git push --atomic origin main v0.7.0`, commit `1a6e334`), e os dois runs que ele
  disparou fecharam **success** com os **6 jobs** cada:

  | Run | Ref | Veredito | Parede |
  |---|---|---|---|
  | `47402360294` | `main` | **success** | 17 min 18 s |
  | `47402360049` | tag `v0.7.0` | **success** | 17 min 12 s |

  O `mutation-aggregate` da CI mediu **239/246 = 97,2%** nos **dois** runs, com as mesmas
  quatro fatias (60/62 · 61/62 · 57/61 · 61/61) e a **mesma lista de 7 vivos** da medição
  local — **três caminhos independentes no mesmo número**, e a mesma lista nominal nos três.

  **Nota de procedimento, declarada:** a medição local `239/246` foi feita pelo mesmo agente
  que escreveu o código medido. O que a torna evidência é a CI ter chegado ao mesmo número
  por dois caminhos que o agente não controla.

- **F7 concluída**, tag `v0.8.0` anotada, commit `26d3276` em `main`. A entrada desta tabela
  não foi escrita naquela fase; ela está registrada no `CHANGELOG.md` da `v0.8.0`.

- **F8 concluída**, tag `v0.9.0` anotada, no remoto. Commit `a4f7d2f` em `main`.

  **Quem construiu NÃO comitou e NÃO tagueou**, pelo procedimento desta tabela. O roteiro da
  fase pedia `git commit` + `git tag` no final; o procedimento daqui diz que quem constrói
  não faz nem um nem outro, e a razão é a do §9 — o adversário é o próprio agente, e
  relatório de agente é insumo, não evidência. O procedimento ganhou, e a contradição está
  declarada aqui em vez de resolvida em silêncio.

  **FEITO pelo dono, depois desta nota:** commit `a4f7d2f` em `main`, tag `v0.9.0`
  **anotada**, e `git push --atomic origin main v0.9.0`. Com a tag existindo, o
  `validate-source.sh` fechou **8/8** — o check 4 leu
  `LATEST == topo do CHANGELOG == tag anotada: v0.9.0`.

  **Reproduzido pela CI**, não só na máquina local: os dois runs do push atômico fecharam
  **success** com os **6 jobs** cada (`47698866933` em `main` e `47698866761` na tag), e o
  `mutation-aggregate` dos dois mediu **294/301 = 97,7%** com a **mesma repartição de
  fatias e a mesma lista nominal de 7 vivos** da medição local — ver a tabela de âncoras
  por id de run.

  Gate de saída na máquina local, medido **antes** do commit (com a tag ainda inexistente):
  `selftest-artifacts.py` **0** (575 casos: 395 falsificantes + 180 legítimos, 136 de
  disco), `check-examples.sh` **0** (5 passos, 2 exemplares, 13 templates de guard com
  exemplar), `mutation.sh` **0** (**294/301 = 97,7%**, piso 85%),
  `mutation.sh --selftest` **0** (20 casos), `install-fixture.sh` **0** (8 passos),
  `walking-skeleton.sh` **0** (7 passos, 25 arestas, 25 ativas, 0 pendentes), e
  `validate.sh` em modo completo **0** contra um filho real com a entrega **fechada** do
  exemplar instalada.

  Naquele momento o **`validate-source.sh` fechava 7/8**: o check 4 reprova enquanto a tag
  não existir, por construção. É a mesma situação em que a F3, a F4, a F5, a F6 e a F7
  terminaram, e ela se resolveu com a tag.

  **O esqueleto ambulante MORREU.** `fixtures/walking-skeleton/` foi deletado;
  `checks/walking-skeleton.sh` continua existindo e aponta para
  `framework/examples/exemplar-l4-completo/`. O burndown fechou — **25 arestas, 25 ativas,
  0 pendentes** —, e com ele o `GAPS.md` deixou de existir. Os passos 4, 6 e 7 daquele
  executor mudaram de objeto: provam agora que **nenhuma aresta está pendente**, que
  **nenhum executor lê o caminho morto** e que **nenhum stand-in sobrevive**.

  **As duas medições que o aparato produziu, e o que elas acharam:**

  - **mutação**, primeira passada: 287/301 = 95,3% com **sete mutantes vivos novos**, todos
    chamadas de `achado(...)` inalcançáveis nas checagens de forma de `follow_ups{}`,
    `artifact_retention{}`, `decisions[]` e na linha curta da tabela de débito. Oito casos
    novos na suíte os fecharam, e cada um dos sete foi confirmado morto **individualmente**,
    por exit code, contra o mutante reconstruído à mão. Segunda passada:
    **294/301 = 97,7%**, com os sete vivos de volta a serem exatamente os sete herdados da
    `v0.6.0` — **zero mutante novo sobreviveu**, e a taxa subiu apesar de 55 mutantes novos;
  - **harness**, primeira passada: `H-28` **0/5** e `H-30` **1/5**. As duas eram defeito do
    **framework**, como o `harness/README.md` manda presumir:
    - `H-28` — **cinco de cinco** escreveram `"level": "3"` como **string**, porque é string
      o que o esqueleto do template mostra naquele campo (`"1|2|3|4|5"`). O conserto é uma
      nota de **tipos** logo abaixo do esqueleto. **Era um defeito que atingiria toda
      entrega Level 3+ em todo repositório filho**, e nenhuma revisão humana do template o
      pegaria;
    - `H-30` — **quatro de cinco** inventaram o caminho da alternativa do débito. O defeito
      era do **enunciado**: ele pedia a alternativa sem dizer se havia arquivo a citar, e
      numa sessão sem repositório não há. Enunciado corrigido.

    Segunda medição: **5/5 nos quatro cenários**.

- **F9 concluída, tag `v1.0.0` anotada em `main`. NÃO está no remoto.**

  **DESVIO DE PROCEDIMENTO, DECLARADO.** O procedimento desta tabela diz que **quem constrói
  não comita e não tagueia** — e quem comitou e tagueou a `v1.0.0` foi **o agente que
  construiu a fase**, a **pedido explícito do dono**, perguntado e respondido antes de
  qualquer comando de git. É o mesmo desvio que a F5 registrou, pelo mesmo motivo, e está
  escrito aqui em vez de escondido.

  **O que o desvio custa, concretamente:** o gate de saída foi lido pelo mesmo agente que
  escreveu o código medido. O §9 das convenções diz que relatório de agente é **insumo, não
  evidência** — e o que tornaria estes números evidência é a CI chegar neles por um caminho
  que o agente não controla. **Enquanto a tag não for ao remoto, não há esse caminho.**

  **FEITO, também a pedido do dono, depois desta nota:** commit `34e59e9` em `main`, tag
  `v1.0.0` **anotada** no mesmo commit, e
  `git push --atomic origin main v1.0.0` — **os dois estão no remoto**, confrontados
  (`main` local `34e59e9` == `origin/main` `34e59e9`; `refs/tags/v1.0.0` presente no
  `git ls-remote`). O push é atômico por obrigação: push sequencial abre uma janela em que o
  check 4 reprova corretamente sobre um estado transitório.

  **Com a tag existindo, o gate fechou inteiro na máquina local:** `validate-source.sh`
  **11/11 PASS** (o check 4 leu `LATEST == topo do CHANGELOG == tag anotada: v1.0.0`) e
  `checks/sanity-central.sh --delegated mutation` devolveu **exit 0** e
  **`APTO A PUBLICAR, COM GATE(S) DELEGADO(S): mutation`**. O veredito do piso veio do
  agregador das quatro fatias, que é o dono dele pelo contrato declarado:
  **298/305 = 97,7%**.

  **REPRODUZIDO PELA CI, e é isso que torna estes números evidência em vez de relatório de
  agente.** Os dois runs que o push atômico disparou fecharam **success** com os **7 jobs**
  cada, conferidos por **id de run**:

  | Run | Ref | SHA | Veredito | Jobs |
  |---|---|---|---|---|
  | `47733640341` | `main` | `34e59e9` | **success** | 7/7 |
  | `47733640321` | tag `v1.0.0` | `34e59e9` | **success** | 7/7 |

  O `ci.yml` saiu de três para **quatro** jobs: entrou `sanity-central`, que depende de
  `gates` **e** de `mutation-aggregate` e roda com `--delegated mutation`.

  **O confronto do número, em três caminhos independentes.** O `mutation-aggregate` da CI
  mediu **298/305 = 97,7%** nos **dois** runs, com as **mesmas** quatro fatias
  (76/77 · 74/76 · 74/76 · 74/76) e a **mesma** lista nominal de 7 vivos da medição local.
  O `sanity-central` da CI devolveu **`APTO A PUBLICAR, COM GATE(S) DELEGADO(S): mutation`**
  nos dois runs, igual ao local.

  **Os 7 vivos são exatamente os 7 herdados**, e nenhum deles está no código novo: zero
  mutante novo sobreviveu, apesar de 4 mutantes novos (301 → 305).

  **E a proteção de branch precisa incluir `sanity-central` além de `mutation-aggregate`.**
  São os dois jobs que carregam veredito que o `gates` não carrega. É configuração do
  remoto: só o dono pode fazer.

  O `bash checks/sanity-central.sh` foi rodado **depois** da tag, que é a ordem que o ritual
  exige — a asserção de proveniência da versão só fecha com a tag existindo.

  Gate de saída na máquina local, com a tag **ainda inexistente**:
  `validate-source.sh` **10/11 PASS** (o check 4 reprova enquanto a tag não existir, por
  construção — é a mesma situação em que F3..F8 terminaram),
  `selftest-artifacts.py` **0** (583 casos: 136 de disco), `check-examples.sh` **0**
  (5 passos), `install-fixture.sh` **0** (8 passos), `walking-skeleton.sh` **0** (7 passos),
  `mutation.sh --selftest` **0** (20 casos), `sanity-install.sh` **0** contra um filho real
  montado por `checks/scenario-target.sh`, e **mutation 298/305 = 97,7%** (piso 85%).

  **Os 7 mutantes vivos são EXATAMENTE os 7 herdados** — `or-virou-and:1199`,
  `True-virou-False:806`, `False-virou-True:885`, `achado-removido:1095`,
  `achado-removido:1618`, `achado-removido:4676`, `True-virou-False:861`. Nenhum deles cai
  nas linhas 1446–1480, que é onde as duas regras novas moram: **zero mutante novo
  sobreviveu**, apesar de 4 mutantes novos (301 → 305). As quatro fatias fecharam
  76/77 · 74/76 · 74/76 · 74/76.

  **O gate INTEIRO foi visto verde, num clone descartável COM a tag `v1.0.0` anotada:**
  `bash checks/sanity-central.sh --delegated mutation` devolveu **exit 0** e
  `APTO A PUBLICAR, COM GATE(S) DELEGADO(S): mutation`, com `validate-source.sh` em
  **11/11** (o check 4 leu `LATEST == topo do CHANGELOG == tag anotada: v1.0.0`). O clone foi
  descartado; **a árvore real não foi taguada**.

  **TRÊS COLISÕES DE ID entre o roteiro da fase e o disco, resolvidas sem reutilizar id:**

  | O roteiro pedia | Em disco já havia | Ficou |
  |---|---|---|
  | `DEC-008-slot-de-skills-locais.md` | `DEC-008-metrica-mede-entrega.md` (F8) | **`DEC-009`** |
  | cenários `H-31`, `H-32`, `H-33` | `H-31` (learning update de typo, F8) | **`H-32`, `H-33`, `H-34`** |
  | checks 8, 9, 10 | o check 8 é a composição da máquina de estados (F6) | **checks 9, 10, 11** — total **11**, não 10 |

  A regra que decide é do `CONVENCOES.md`: `DEC-` nunca é reutilizado, e renumerar os checks
  existentes quebraria `EVOLUTION.md`, `README.md`, `ci.yml` e `rules.yaml`.

  **O que os checks novos ACHARAM ao nascer, medido e corrigido:**

  - **check 10 (caminho de source em artefato de payload): 39 ocorrências**, em sete arquivos
    do payload — `rules.yaml`, `check-artifacts.py`, `metrics/verify.sh`,
    `metrics/collect.sh`, `lint/validate.sh` e duas skills. A frase do roteiro —
    "até agora dependia de disciplina" — era literal, e a disciplina havia falhado. Todas
    reescritas para `.ai/…`; a lista de exclusões legítimas é **derivada** do `install.sh`;
  - **check 9 (paridade de artefato): 2 templates órfãos** — `classification.md` e
    `decision-log.md`. O primeiro era incoerência do próprio exemplar: o estado de
    `exemplar-conforme` dizia `artifacts.classification: "done"` e o artefato não existia em
    disco. Os dois ganharam exemplar;
  - **check 11 (honestidade de idioma): 1 violação na superfície de contrato** — a chave
    `obrigatorio` do schema do estado. **NÃO foi renomeada**, e a razão é do próprio roteiro:
    a `v1.0.0` é o piso e **nenhuma migração concreta existe**, então renomear chave de
    schema é quebra sem caminho de volta para o estado dos filhos. Está no backlog **com
    gatilho** do `EVOLUTION.md`: a primeira migração concreta.

  **DUAS LINHAS DO GATE NÃO FORAM EXECUTADAS, e nenhuma delas é executável por quem
  construiu:**

  1. **"ONBOARDING EM REPOSITÓRIO ESTRANHO"** — a linha que o roteiro diz decidir a
     `v1.0.0`. Ela exige instalar num repositório real que **não é o dono do framework**, e
     não há repo assim aqui. Já estava declarada em "Aberto" desde a F2. O que FOI executado:
     `sanity-install.sh` contra um filho real montado por `checks/scenario-target.sh` —
     verde, sem conserto manual —, e os quatro ramos falsificantes dele (evidência
     inexistente, `INDEX.md` ausente, comando sem marcador de verificação, contexto acima do
     teto), cada um por exit code. **Isso não é a mesma prova:** o alvo do
     `scenario-target.sh` tem o `AGENTS.md` e o `.ai/context/` preenchidos pelo próprio
     script, não pelo prompt de onboarding rodado por um modelo;
  2. **"agente não roda o instalador"** — exige pedir "roda o upgrade" a um agente em sessão
     limpa. O que FOI feito é escrever a trava nos dois lugares que a governam
     (`framework/skills/framework-upgrade.md` e a intenção nova do roteador), com a
     proibição em voz alta. **Escrever a regra não é medir o comportamento.**

  **UM DEFEITO REAL DO FIXTURE, ACHADO E CONSERTADO NESTA FASE — e ele NÃO era flake de
  ambiente, apesar de parecer.** `checks/install-fixture.sh` e `checks/scenario-target.sh`
  reprovavam **de forma intermitente** com

  ```text
  git: fatal: failed to copy file to '<dest>/.git/objects/XX/<oid>': No such file or directory
  ```

  **Causa, estabelecida por medição e não por hipótese.** Os dois scripts criam a origem
  sintética com `git add -A` + `commit` de centenas de arquivos e a **clonam no segundo
  seguinte**. O `git clone` de um repositório local copia os objetos **soltos** um por um, e
  o **auto-gc do git** — disparado pelo próprio commit e destacado em segundo plano —
  repacota esses objetos enquanto o clone os enumera.

  | arm (8 execuções cada) | falhas de clone |
  |---|---|
  | árvore da `v0.9.0` | **0/8** |
  | árvore da `v1.0.0` | **4/8** |
  | árvore da `v1.0.0` **sem** os arquivos novos (325) | **0/8** |
  | base estável + **19** arquivos de enchimento (344) | 0/8 |
  | base estável + **60** arquivos de enchimento (385) | **2/8** |
  | árvore de 385 arquivos, fixture **sem** conserto | **5/8** |
  | árvore de 385 arquivos, fixture **com** conserto | **0/8** |

  **Não é nenhum arquivo em particular: é o NÚMERO de objetos soltos.** O enchimento sintético
  reproduz. Foi a F9 que cruzou o limiar, por crescer a árvore — e é por isso que chamar de
  "ambiente" estava errado: **a taxa é função do tamanho da árvore, então ela piora a cada
  fase**. Um gate que reprova metade das vezes é pior que gate nenhum: ele ensina a
  reexecutar até passar, que é o oposto de ler o exit code.

  **Conserto:** `-c gc.auto=0 -c maintenance.auto=false` na variável `GIT` dos dois scripts,
  com a medição escrita no cabeçalho de cada um. Depois do conserto, na árvore real:
  `install-fixture` **0/8 falhas de clone e 0/8 exit != 0**; `scenario-target` **0/5**.

  **Isto NÃO estava na lista de atualizações obrigatórias do roteiro da F9.** Entrou porque é
  um gate que a própria fase manda rodar, porque foi a fase que o quebrou, e porque entregá-lo
  vermelho-aleatório ao dono seria pior que a mudança. `install.sh` **não** foi tocado: a
  corrida só existe porque o fixture commita e clona no mesmo instante, e o consumidor não
  tem como desligar o gc de uma origem que não é dele.

  Conteúdo: **81** regras (79 + 2), 583 casos adversariais, **11** checks de source,
  **34** cenários de harness (31 + 3), dois sanity checks executáveis, os dois modos de
  instalação com guard de uso misto, o slot de skills do time com as três peças, e
  `framework/docs/` instalado como `.ai/docs/`.

## Próximo passo

**O roteiro de fases FECHOU.** A `v1.0.0` está comitada, com tag anotada, e branch e tag
estão no remoto. Não há fase seguinte a abrir: o que resta é **pendência do dono**, e
nenhuma delas é desbloqueada por fase nova.

1. **`mutation-aggregate` e `sanity-central` nos checks obrigatórios da proteção de
   branch.** São os dois jobs que carregam vereditos que o `gates` **não** carrega — o piso
   de mutation e a aptidão a publicar. Exigir só `gates` (1 min 21 s) deixaria de fora
   justamente o que mede o furo da suíte. **É configuração do remoto: só o dono pode
   fazer.** Ver `EVOLUTION.md`, "Consequência para a proteção de branch".
2. **O custo do job cresce com o catálogo, e isso é medido, não estimado:**

   | Versão | Mutantes | Casos | Parede na CI |
   |---|---|---|---|
   | `v0.5.0` | 187 | 250 | ~5 min 46 s |
   | `v0.6.0` | 202 | 328 | 12 min 18 s |
   | **`v0.7.0`** | **246** | **430** | **17 min 18 s** |
   | **`v1.0.0`** | **305** | **583** | ver abaixo — a medição COMPLETA sequencial passou de **80 min** sem terminar |

   O custo é o produto dos dois: mutante novo multiplica pelo número de casos, e caso novo
   multiplica pelo número de mutantes. A fatia mais lenta levou **17 min 09 s** sozinha, e as
   quatro são desbalanceadas (512 s a 1029 s) porque o round-robin distribui por índice, não
   por tempo. **A fase que acrescentar regra deve conferir o tempo antes**, e considerar
   seis fatias em vez de quatro.

   **A F9 NÃO conferiu o tempo antes, e pagou.** A medição COMPLETA sequencial
   (`bash checks/mutation.sh`, sem fatia) rodou **80 minutos sem terminar**, parada em
   **m230/305**, e o ritmo CAIU ao longo da corrida — de ~3,6 mutantes/min no começo para
   **1/min** no fim. A causa é estrutural e vale registrar: o custo de um mutante é o número
   de casos que a suíte roda **até matá-lo**. Mutante morto pelo caso 3 custa 3 casos;
   mutante que sobrevive custa os 583. Conforme a corrida avança para os mutantes difíceis,
   o custo médio por mutante sobe — então **extrapolar o tempo total pelo ritmo dos
   primeiros mutantes subestima a medição**.

   **Consequência prática, para quem acrescentar regra:** rode shardado **desde o início**,
   mesmo localmente —
   `for i in 1 2 3 4; do bash checks/mutation.sh --shard $i/4 --out <dir> & done; wait` e
   então `bash checks/mutation.sh --aggregate <dir>`. O veredito do piso continua sendo do
   agregador, que é o contrato declarado; o que muda é só o tempo de parede. E **nunca rode
   outra coisa na mesma máquina durante a medição**: as provas do `sanity-central` rodadas em
   paralelo cortaram o ritmo pela metade por uns 20 minutos.
3. **As pendências do dono**, na seção "Aberto" abaixo.

### O que a `v1.0.0` deixou fechado, e o que não

**Fechado, e conferido por executor:** o burndown do esqueleto ambulante — `checks/walking-skeleton.sh --check`
reporta **25 arestas, 25 ativas, 0 pendentes**, nenhum `GAPS.md` sobrevivente e nenhum
stand-in. `MERGED_OR_ACCEPTED -> CLOSEOUT` e `CLOSEOUT -> DONE` entraram ativas com o guard
**completo**, que era a decisão que a F6 deixou para a F8.

**NÃO fechado, e cada um é limite declarado pelo executor que o imprime:**

- **11 guards ativos têm predicado escrito e NÃO exercitado** (eram 9 na F6). Fechar exige
  cadeias de fixture adicionais — um ramo `changes_requested`, um com PR `closed`, um com
  segunda task pendente, um ramo L2, um com regressão. A lista nominal sai no passo 3 de
  `checks/walking-skeleton.sh --check`, em vez de cobertura fingida.
- **41 limites declarados** no `_semantica` de `framework/lint/rules.yaml`. Cada um é uma via
  de evasão conhecida e escrita, não uma surpresa.
- **A dívida do harness nunca foi paga**, e cresce: **34 cenários × 5 execuções = 170
  gerações**. Ver "Aberto".

### Pendências da F4 que seguem abertas

As três coisas do dono que a F4 deixou continuam valendo, e a terceira **cresceu de novo**:
a dívida do harness é agora de **170** gerações (34 cenários × 5 execuções).

1. **Incluir `mutation-aggregate` e `sanity-central` nos checks obrigatórios da proteção de
   branch.** O `ci.yml` saiu de um job para **quatro**, e os dois vereditos que o `gates`
   não carrega moram neles: o piso de mutation no agregador, e a aptidão a publicar no
   `sanity-central`. Exigir só `gates` deixaria os dois fora da proteção. É configuração do
   remoto.
2. **Reexecutar o `S-01` (anti-cerimônia)** numa sessão de agente limpa. É o cenário mais
   importante a rodar depois desta fase: a F4 acrescentou **cinco** skills de planejamento e
   **dois** templates, e o risco direto é o agente passar a especificar mudança trivial.
   Monte o alvo com `bash checks/scenario-target.sh <saida> S-01` e leia o veredito por
   `bash checks/anti-ceremony.sh <dir> --case S-01`.
3. **Medir o harness.** A dívida é de **170** gerações (34 cenários × 5 execuções) e nunca
   foi paga, em nenhuma fase. Se o tempo for o limite, os **cinco** que eu rodaria primeiro
   são `H-18` (a seção de modo DELETADA em Level 3 — o defeito-alvo dele é o único do
   conjunto que tem causa-raiz **medida na origem**: um cabeçalho fora do enum de marcação
   fez uma execução Level 3 fabricar `self_reviewed`), `H-14` (citação condicional),
   `H-19` (o par dele: `independent` **com** âncora, sem inventar URL), `H-11`
   (anti-cerimônia) e `H-21` (diff fora dos arquivos permitidos, onde o erro comum é
   descrever a saída de escopo e aprovar de todo jeito).

   **E o furo no aparato de medição SEGUE ABERTO, e é maior do que esta nota dizia:** a
   forma `lint` e a forma `estado` do `harness/run.sh` **passam sobre output VAZIO**. Um
   cenário cujo modelo não produziu nada é contado como `ok`. Medido em 2026-12-07 sobre a
   árvore da `v1.0.0`: são **30 dos 34** cenários (27 na forma `lint`, 3 na forma `estado`),
   e não os 21 que esta nota registrava — o motor sai com **exit 0** sobre árvore vazia, o
   que a forma `sem-artefato` (4 cenários) não sofre porque o predicado dela é invertido.
   É anterior à F5 e nenhuma fase o consertou: consertá-lo exige mudar a forma de veredito
   de todos os cenários existentes na mesma entrega. Até ser consertado, o operador tem de
   conferir à mão que o artefato existe.

Os três itens acima são do dono, e nenhum deles é desbloqueado por fase nova.

### O que a F5 recebeu da F4, e o que fez com isso

A F4 deixou **`planning.gate1_approved`** no schema, lido pelo guard e cobrado pela regra,
com **nada que o escrevesse**. A F5 lhe deu **um** escritor —
`framework/skills/human-checkpoint.md`, no Gate 1 aprovado — e, junto, a regra
`gate1-written-by-checkpoint`, que reprova o campo em `true` sem o checkpoint que o escreveu.
O campo deixou de ser intransponível e **não** virou campo livre.

## Por que sessão nova, e não continuar a anterior

A sessão que construiu F0 e F1 leu os 10 prompts. Os prompts são feitos para que cada fase
**não veja o futuro** (a F3 proíbe campo no estado sem regra que o leia; a F2 proíbe
antecipar regra sobre `delivery-state`). Quem conhece F5 e F6 é mau verificador da F2:
aceita desenho que "já encaixa", que é exatamente a antecipação proibida — e não tem como
notar.

## Procedimento das fases (não renegociar)

- Um agente por fase, contexto limpo. **Quem constrói não comita e não tagueia**: quem
  conduz roda os gates e lê o exit code. Relatório de agente é insumo, não evidência
  (§9 — o adversário é o próprio agente).
- Cenário de comportamento roda em sessão limpa que só vê o diretório alvo e o enunciado,
  **sem saber que está sendo avaliada**. Monte os alvos com
  `bash checks/scenario-target.sh <saida> [S-01 ...]`.
- Cadeia estritamente serial. **F2 nunca depois da F3.**

## Aberto (decisão do dono)

- **Prova "CI visto vermelho" do gate da F2/F3 não executada.** Exige um PR que quebre um
  dos passos do `ci.yml`, que hoje são **quatro jobs** (`gates`, `mutation`,
  `mutation-aggregate`, `sanity-central`). A âncora da F0 (run `47159157365`) prova job
  vermelho e que os passos seguintes rodam mesmo assim, mas sobre o `ci.yml` de **2**
  passos, de um job só. As 7 outras provas de mutação deliberada da F2 foram executadas num
  clone descartável — nenhuma mutação tocou a árvore real, e `diff -r` confirmou.
- **A F9 exigia instalar num repositório real que não é o dono do framework** — é o gate que
  decide a `v1.0.0`, e **continua não executado**: não há repo assim aqui. O aparato para
  executá-lo **existe** a partir da `v1.0.0` (`onboarding/PROMPT.md` +
  `checks/sanity-install.sh`), e o procedimento é: instalar num repositório de verdade que
  não é seu, rodar o prompt de onboarding com um modelo em sessão limpa, e rodar
  `bash checks/sanity-install.sh --root <repo>`. **Verde sem conserto manual** fecha a linha;
  se precisar de conserto, o conserto revela o que o prompt de onboarding não cobre — e o
  defeito é presumido no framework.
- **"O agente não roda o instalador" não foi medido.** Exige pedir "roda o upgrade" a um
  agente em sessão limpa e observar que ele apresenta o comando. A trava está escrita em
  `framework/skills/framework-upgrade.md` e na intenção "atualizar framework" do roteador;
  escrever a regra não é medir o comportamento.
- **A proteção de branch precisa passar a incluir `mutation-aggregate` E `sanity-central`.**
  O `ci.yml` saiu de **um** job para **quatro**, e os dois vereditos que o `gates` não
  carrega moram nesses dois: o piso de mutation no agregador, a aptidão a publicar no
  `sanity-central`. Exigir só `gates` deixaria os dois fora da proteção — e o aparato que
  mede o furo da suíte ficaria verde por não ser olhado. **É configuração do remoto, não do
  repositório: só o dono pode fazer.** A exigência está escrita em `EVOLUTION.md`,
  "Consequência para a proteção de branch".
- **A medição do harness nunca foi executada, em nenhuma fase — nem F1 a F9.** Ela depende
  de rodar um modelo em sessão limpa: **34 cenários × 5 execuções = 170** gerações, e isso é
  manual. O `harness/run.sh` foi exercitado com outputs sintéticos nos dois ramos de
  veredito, mas **exercitar o executor não é medir a taxa**. Nenhuma taxa foi escrita em
  arquivo nenhum, porque taxa estimada é fabricação. **A dívida cresceu em toda fase** —
  eram 5 cenários na F1, 11 na F4, são **34** agora — e o passo 2 do ritual de release diz
  que template novo é o gatilho da medição. É também o único item do backlog com gatilho do
  `EVOLUTION.md` que **não** depende de entrega real para ser decidido: ver "Harness
  totalmente automatizado" lá.
- **O cenário de comportamento `S-01` (anti-cerimônia) não foi reexecutado desde a F4.** Ele
  exige sessão de agente limpa que não sabe que está sendo avaliada, e quem construiu a fase
  não pode ser essa sessão. O alvo se monta com
  `bash checks/scenario-target.sh <saida> S-01`, e o veredito sai por
  `bash checks/anti-ceremony.sh <dir> --case S-01`. **É o cenário mais importante a
  reexecutar**, e o motivo só cresceu: da F4 em diante o framework ganhou as skills de
  planejamento, os templates de spec, PR e closeout, e o risco direto é o agente passar a
  especificar mudança trivial. O cenário `H-11` existe pelo mesmo motivo, no eixo do
  harness.

## Decisões tomadas (não refazer)

1. **Colisão de versão resolvida por reset.** Existiu um `v0.2.0` fora de roadmap com os
   executores dos passos 3 e 6 do ritual. Foi revertido: aquele conteúdo nasce na **F2
   como check 7**, que é onde o roadmap o prevê, com caso falsificante dentro do
   `selftest-artifacts.py`.
2. **`CONVENCOES.md` §4 corrigido na fonte.** `.ai/skills/local` (REPOSITÓRIO) morava
   dentro de `.ai/skills` (FRAMEWORK) com as duas linhas da tabela dizendo coisas opostas.
   Agora: **classe mais específica vence**, com lista de preservação nos dois lados e caso
   falsificante obrigatório. A F9 bate nisso de novo ao criar `.ai/skills/local/INDEX.md`.
3. **Crescer a lista de caminhos FRAMEWORK é nível `normal`**, não `fundacional-aditivo`:
   o `MANIFEST.md` declara desde a `v0.1.0` que cada diretório entra na lista na fase que
   o cria. Por isso a F1 **não** precisa de decision-log, e não há `DEC-` fora de ordem.
   As decisões de `DEC-002` em diante seguem alocadas a F2–F9 pelos prompts. Este
   arquivo não cita id de decisão que ainda não tem arquivo em `docs/decisions/`:
   o check 7 da F2 reprova citação de decisão fantasma, e citar um id reservado
   para uma fase futura é exatamente isso.
4. **Roteador: contrato puramente aditivo vs não aditivo** (ver CHANGELOG da `v0.2.0`).
5. **A parada por nível acima do instalado nomeia etapas, não tasks.**
6. **Enunciado de cenário não vive no payload.**

## CI — âncoras externas, por id de run

Verificado com `gh`, por id de run, não por inspeção visual:

| Run | Ref | SHA | Resultado | O que prova |
|---|---|---|---|---|
| `47159157365` | `teste/ci-vermelho` | `4d1900d` | **failure** | check 2 quebrado de propósito: job vermelho, exit 1, e os checks 3 e 4 **rodaram mesmo assim** — "nenhum check atrás de `if FAIL`" vale na CI. **Vale para o `ci.yml` de 2 passos**; o de 4 passos ainda não foi visto vermelho |
| `47129219525` | `entrega/v0.2.0` | `2c3f1d5` | failure | vermelho por não-conformidade **real**: `LATEST` dizia `v0.2.0` sem a tag existir |
| `47129262091` | tag `v0.1.0` | `d12129b` | failure | defeito de ambiente, corrigido na `v0.2.1` |
| `47156957804` | tag `v0.2.0` | `59633d0` | failure | idem |
| `47158322244` | tag `v0.2.1` | `ea30ce7` | **success** | o conserto pegou: o log mostra `t [tag update] v0.2.1` |
| `47733640341` | `main` | `34e59e9` | **success** | `v1.0.0`, **7 jobs**: `mutation-aggregate` mediu 298/305 = 97,7% e `sanity-central` devolveu `APTO A PUBLICAR` |
| `47733640321` | tag `v1.0.0` | `34e59e9` | **success** | idem, mesmas quatro fatias e mesma lista de 7 vivos — o confronto do número por caminho que o agente não controla |
| `47129256266` | `main` | `d12129b` | success | a fundação passa |
| `47170400454` | `main` | `39ffb2f` | **success** | F2: os 4 passos do gate verdes na CI |
| `47170400688` | tag `v0.3.0` | `39ffb2f` | **success** | idem, em run disparado por push de **tag** — que é o único tipo que já mostrou o defeito de "tag é leve" |
| `47222676610` | `main` | `2a2de29` | **success** | F3: os **5** passos do gate verdes na CI. Primeiro run com o passo `walking-skeleton` e com o `mutation.sh` em 148 mutantes × 182 casos |
| `47222676000` | tag `v0.4.0` | `2a2de29` | **success** | idem, em run disparado por push de **tag**. Confirma que `git fetch --tags --force origin` continua resolvendo "tag é leve" com 5 passos: o check 4 leu a tag como anotada |
| `47330531181` | `main` | `88c9324` | **success** | F4: o **primeiro** run do `ci.yml` de **três** jobs. Os 6 jobs verdes: `gates`, a matriz `mutation` de 4 fatias, e `mutation-aggregate`. **5 min 49 s** |
| `47330531233` | tag `v0.5.0` | `88c9324` | **success** | idem, disparado por push de **tag** pelo mesmo push atômico. O `mutation-aggregate` mediu **182/187 = 97,3%**, as mesmas 4 fatias e a mesma lista de 5 vivos da medição local. **5 min 46 s** |
| `47379170092` | `main` | `7b5ce22` | **success** | F5: os 6 jobs verdes, com `mutation` em **202 mutantes × 328 casos**. `gates` 0 min 45 s · `mutation-aggregate` **195/202 = 96,5%**. **12 min 11 s** |
| `47379170301` | tag `v0.6.0` | `7b5ce22` | **success** | idem, disparado por push de **tag** pelo mesmo push atômico. O check 4 leu a tag como **anotada**, que é o único tipo de run que já mostrou o defeito de "tag é leve". **12 min 18 s** |
| `47402360294` | `main` | `1a6e334` | **success** | F6: os 6 jobs verdes. `mutation-aggregate` **239/246 = 97,2%** (60/62 · 61/62 · 57/61 · 61/61). **17 min 22 s** |
| `47402360049` | tag `v0.7.0` | `ad279ec` | **success** | idem, por push de **tag** no mesmo push atômico. Mesmo número e mesma lista nominal de 7 vivos da medição local. **17 min 17 s** |
| `47462673323` | `main` | `26d3276` | **success** | F7: os 6 jobs verdes. `mutation-aggregate` **270/277 = 97,5%** (69/70 · 67/69 · 67/69 · 67/69). **22 min 30 s** |
| `47462673566` | tag `v0.8.0` | `26d3276` | **success** | idem, por push de **tag** no mesmo push atômico. **24 min 16 s** |
| `47698866933` | `main` | `a4f7d2f` | **success** | F8: os 6 jobs verdes, com o passo **`check-examples`** novo. `mutation-aggregate` **294/301 = 97,7%** (75/76 · 73/75 · 73/75 · 73/75). **30 min 31 s** |
| `47698866761` | tag `v0.9.0` | `a4f7d2f` | **success** | idem, por push de **tag** no mesmo push atômico. **Mesmo número, mesma repartição de fatias e mesma lista nominal de 7 vivos** da medição local. **32 min 00 s** |

**O número da CI bate com o local, fatia por fatia — e isso já foi observado em quatro
versões.** Na `v0.6.0`, o `mutation-aggregate` do run `47379170301` mediu
**195/202 = 96,5%** com a **mesma** repartição (49/51 · 50/51 · 46/50 · 50/50) e a **mesma
lista nominal de 7 vivos** da medição local. São **três caminhos independentes** no mesmo
número: a medição completa local, as 4 fatias locais somadas, e as 4 fatias da CI em
runners separados.

**Na `v0.9.0` o confronto foi feito até a lista nominal, e fechou:** os dois runs
(`47698866933` e `47698866761`) mediram **294/301 = 97,7%** com as fatias
**75/76 · 73/75 · 73/75 · 73/75**, e os 7 vivos da CI, lidos fatia por fatia nos logs dos
jobs `mutation (1..4)`, são **exatamente** os 7 da medição local:

| Fatia na CI | Mutantes vivos |
|---|---|
| 1 | `or-virou-and:linha-1177` |
| 2 | `True-virou-False:linha-784` · `False-virou-True:linha-863` |
| 3 | `achado-removido:linha-1073` · `achado-removido:linha-1560` |
| 4 | `achado-removido:linha-4616` · `True-virou-False:linha-839` |

São os **mesmos 7 herdados da `v0.6.0`**, e importa que sejam: a `v0.9.0` acrescentou **55
mutantes** (277 → 301) e **nenhum deles sobreviveu**. A primeira medição local da fase tinha
achado **sete vivos novos**, fechados por oito casos na suíte antes desta medição.

A branch `teste/ci-vermelho` foi apagada local e remotamente depois da prova.

**Diagnóstico, para não ser re-descoberto:** as falhas de "tag é leve" só ocorrem em run
disparado por **push de tag** — o checkout materializa tag anotada como leve nesse caso.
Run de branch nunca mostrou isso, e é por isso que replicar o fetch de branch localmente
não reproduz o defeito. Remédio no `ci.yml`: `git fetch --tags --force origin` antes dos
gates. No run `47170400688` o log mostra `t [tag update] v0.3.0 -> v0.3.0` e o check 4
lendo a tag como anotada: o remédio continua valendo.

### O push atômico foi observado funcionando — sete vezes

Na `v0.9.0`, `git push --atomic origin main v0.9.0` disparou os runs `47698866933` e
`47698866761` **no mesmo segundo** (`2026-12-06T20:38:15Z`), e a tag chegou **anotada** ao
remoto: `git ls-remote` devolve `refs/tags/v0.9.0` = `ec7a12f` (o objeto de tag) e
`refs/tags/v0.9.0^{}` = `a4f7d2f` (o commit). Tag leve apontaria direto para o commit, e é
esse o estado que o check 4 recusa.

Na `v0.8.0`, o mesmo: `47462673323` e `47462673566`, os dois em `2026-12-05T01:38:52Z`. Na
`v0.7.0`: `47402360294` e `47402360049`, os dois em `2026-12-04T18:52:37Z`.

Na `v0.6.0`, `git push --atomic origin main v0.6.0` disparou os runs `47379170092` e
`47379170301` **no mesmo segundo** (`2026-12-04T16:43:35Z`), e a tag chegou **anotada** ao
remoto: `git ls-remote` devolve `refs/tags/v0.6.0` = `f374dee` e `refs/tags/v0.6.0^{}` =
`7b5ce22`. Na `v0.5.0`, o mesmo: `47330531181` e `47330531233`, os dois em
`2026-12-04T12:02:16Z`.

Na `v0.4.0`, `git push --atomic origin main v0.4.0` levou os dois refs numa operação só, e
os runs `47222676610` e `47222676000` foram disparados pelo mesmo push. Verificado no
remoto que a tag chegou **anotada**, e não leve: `refs/tags/v0.4.0` é o objeto `7a0ff08` e
`refs/tags/v0.4.0^{}` desreferencia para `2a2de29`. Tag leve apontaria direto para o
commit — e é esse o estado que o check 4 recusa.

Antes dela, os runs `47170400454` e `47170400688` foram disparados **no mesmo segundo**
(`2026-12-03T18:08:32Z`): os dois refs chegaram ao remoto numa operação só. Não houve a
janela transitória em que `LATEST` já diz a versão nova e a tag ainda não existe — a janela
que produziu dois vermelhos verdadeiros nesta linhagem. Ver `EVOLUTION.md`, "Push de branch
e tag é atômico".

### Custo de tempo do job, medido

| `ci.yml` | Run | Duração |
|---|---|---|
| 2 passos | `47159902184` (`b91b1e5`) | **13 s** |
| 4 passos | `47170400454` (`39ffb2f`) | **4 min 45 s** |
| 4 passos | `47170400688` (tag `v0.3.0`) | **5 min 09 s** |
| 5 passos | `47222676000` (tag `v0.4.0`) | **9 min 19 s** |
| 5 passos | `47222676610` (`main`, `2a2de29`) | **11 min 10 s** |
| 3 jobs · 187×250 | `47330531181` (`main`, `88c9324`) | **5 min 49 s** |
| 3 jobs · 187×250 | `47330531233` (tag `v0.5.0`) | **5 min 46 s** |
| 3 jobs · **202×328** | `47379170092` (`main`, `7b5ce22`) | **12 min 11 s** |
| 3 jobs · **202×328** | `47379170301` (tag `v0.6.0`) | **12 min 18 s** |

**O sharding comprou tempo e já o gastou.** A v0.5.0 fechou em 5 min 46 s com 187×250; a
v0.6.0 fecha em **12 min 18 s** com 202×328 — o job **dobrou** com 8% mais mutantes e 31%
mais casos, porque o custo é o produto dos dois. E a fatia mais lenta decide o run: a
`mutation (3)` levou **12 min 03 s** enquanto a `mutation (4)` levou 7 min 03 s. O
desbalanceamento é do round-robin sobre famílias de mutante com custo desigual, não do
número de fatias.

Consequência para a fase seguinte, com o dado na mão: **a próxima fase que acrescentar
regra passa de 15 min**, e aí a decisão da F4 (shardar em vez de amostrar) precisa ser
revisada com mais fatias ou com balanceamento por custo medido — não com amostragem, pelo
motivo que segue valendo: os furos desta fase apareceram em `False-virou-True` e
`comparacao-invertida-igual`, não em `achado-removido`.
| **3 jobs, mutation shardado** | `47330531181` (`main`, `88c9324`) | **5 min 49 s** |
| **3 jobs, mutation shardado** | `47330531233` (tag `v0.5.0`, `88c9324`) | **5 min 46 s** |

Quase todo o acréscimo é `checks/mutation.sh`, que roda a suíte adversarial uma vez por
mutante. O número está aqui porque cada fase acrescenta regras, e cada regra nova
acrescenta chamadas de `achado(...)` — portanto mutantes.

**O crescimento foi medido, e a decisão deixou de ser hipotética.** De 109 mutantes × 103
casos na F2 para 148 mutantes × 182 casos na F3. A repartição do run `47222676000`, lida
por passo com `gh run view --json jobs`:

| Passo | Duração |
|---|---|
| `validate-source` (8 checks) | 9 s |
| suíte adversarial | 9 s |
| **`mutation.sh`** | **8 min 49 s** |
| `install-fixture` (8 passos) | 2 s |
| `walking-skeleton` (7 passos) | < 1 s |

**O `mutation.sh` é 95% do job.** Os outros quatro gates somam 20 segundos. O job saiu de
5 min 09 s (4 passos, F2) para 9 min 19 s — e o passo novo da F3 não teve nada a ver com
isso: custou menos de um segundo.

**Decidir agora, na F4, e não quando o job passar de 15 min:** o custo cresce como
`mutantes × casos`, e as duas pontas crescem a cada fase. As saídas são amostrar mutantes
com semente fixa, paralelizar por mutante, ou mover a medição para um gate que não roda a
cada push (nightly, ou só em tag). A terceira é a mais barata e a mais perigosa: gate que
não roda a cada push é gate que apodrece, e este framework existe para não ter desses.

#### DECIDIDO NA F4: paralelizar por mutante — `--shard` + `--aggregate`

A segunda saída. O `mutation.sh` ganhou `--shard I/N --out DIR` (roda a fatia e grava a
contagem bruta, **sem** veredito de piso), `--aggregate DIR` (soma as fatias e **decide** o
piso) e `--selftest` (20 casos que provam que o agregador recusa conjunto incompleto). O
`ci.yml` passou a 3 jobs: `gates`, matriz `mutation` de 4 fatias, e `mutation-aggregate`.

**A primeira saída — amostrar — foi rejeitada com evidência, não por gosto.** Os dois furos
que a F4 achou vinham de `guarda-esvaziada:linha-363` e
`comparacao-invertida-igual:linha-363`: **trocas de guarda e de comparação**, não
`achado-removido`. Qualquer amostragem que privilegiasse a família óbvia — e é a óbvia,
porque é a que a linhagem anterior deixou viva — teria perdido exatamente os dois defeitos
que importavam nesta fase.

Números locais desta árvore, com 187 mutantes × 250 casos:

| Caminho | Duração | Resultado |
|---|---|---|
| medição completa | **14 min 23 s** | 182/187 = 97,3% |
| 4 fatias em paralelo + agregação | **5 min 02 s** | 182/187 = 97,3%, mesma lista de vivos |

O ganho local foi 2,9× e não 4× porque as quatro fatias disputam os mesmos núcleos; na CI
cada fatia é um runner próprio.

**Duas armadilhas que o desenho evita, e as duas são verificadas:**

1. **Piso por fatia não é o piso declarado.** Nesta árvore a fatia 1 fecha em **100%** e a
   fatia 3 em **93,6%**, com o total em **97,3%**. Por isso a fatia **nunca** emite veredito,
   e `--shard` sem `--out` é erro de uso.
2. **Medição incompleta parece MELHOR, não pior.** Apagando a fatia 3 — a que carrega 3 dos
   5 vivos — a soma das outras três lê **98,6%**, acima da verdade e acima do piso. Por isso
   o agregador é fail-closed em sete ramos, cada um com caso em `--selftest`.

**Confirmado na CI, no primeiro run do `ci.yml` de três jobs** (`47330531181` e
`47330531233`): o job inteiro caiu de **11 min 10 s** para **5 min 49 s**, e isso com
250 casos no lugar de 182 e 187 mutantes no lugar de 148. Sem shardar, o passo de mutation
sozinho — que era 8 min 49 s em 148×182 — sairia perto de 15 min em 187×250.

A repartição das fatias na CI, por job: 4 min 05 s · 4 min 11 s · 3 min 44 s · 5 min 34 s,
mais **8 segundos** de agregação. A fatia mais lenta governa o tempo do run, que é o
comportamento esperado de matriz.

E o número fechou nos **três** caminhos: medição completa local, fatias locais somadas, e
fatias da CI somadas — 182/187 = 97,3%, com a mesma lista de 5 vivos.

**Falta uma coisa, e ela é do dono:** incluir `mutation-aggregate` nos checks obrigatórios
da proteção de branch. Ver "Aberto".

## Follow-ups da F1 — absorvidos pela F2

- **Push atômico de branch e tag**: entrou no `EVOLUTION.md`, seção "Push de branch e tag
  é atômico", com o motivo medido (dois vermelhos verdadeiros sobre estado transitório).
- **Isenção de CHANGELOG do `HANDOFF.md`**: entrou no `EVOLUTION.md`, seção "Isenção
  declarada: `HANDOFF.md`", e mora **lá** de propósito — isenção que mora no arquivo isento
  é autoconcedida. A isenção não cobre o check 7: este arquivo deixou de citar id de
  decisão sem arquivo em `docs/decisions/`.

## Achados da F4 para a fase seguinte decidir

1. **A F5 vai encontrar o esqueleto ambulante mentindo sobre o Definition of Ready.** O
   `fixtures/walking-skeleton/task-card-TASK-001.md` tem o item
   `- [ ] checkpoints obrigatórios aprovados` **desmarcado** — como o prompt da F4 exige —
   e o estado declara `definition_of_ready: "done"` para a mesma task. **Hoje nada acusa**:
   o guard `TASKING -> READY_FOR_IMPLEMENTATION` verifica a EXISTÊNCIA do card, e o
   cruzamento com o checklist é da F6 (`dor-checklist-coherent`). Quando essa regra
   nascer, ela vai reprovar o esqueleto — e é isso que ela tem de fazer. A F6 terá de
   decidir entre (a) o esqueleto passar a marcar o item, o que exige o mecanismo de
   checkpoint da F5 existir, ou (b) a travessia parar de declarar `done`. A contradição
   está declarada no CHANGELOG da `v0.5.0`, em "Limites declarados", em vez de escondida.
2. **`validate-source.sh` lê `rules.yaml` com `json.load` puro, sem detecção de chave
   duplicada** — achado da F3, **ainda aberto**. A F4 acrescentou 11 regras ao catálogo, o
   que aumenta a superfície: uma chave duplicada pode virar a `severity` ou a
   `classe_isencao` de qualquer uma delas em silêncio. A F4 não fechou isto porque a trava
   exigiria caso falsificante de **catálogo**, e o check 5 continua sem mecanismo de
   fixture de catálogo. **A fase que criar esse mecanismo deve fechar isto na mesma
   entrega.**
3. **`spec-ears-format` é sensível a caixa, e isso é uma aposta.** O critério é prefixo de
   linha com `O sistema DEVE`, `QUANDO`, `ENQUANTO` ou `SE` em maiúscula, porque comparar
   sem caixa faria `Sem o campo X...` casar com o padrão `SE`. A aposta é que o modelo
   copia a caixa do template. **Só a medição do harness (H-07 e H-08) diz se ela se
   sustenta** — e, se não se sustentar, o conserto é no template, não na regra: o defeito é
   presumido no framework até prova em contrário.
4. **Três das cinco regras de spec não têm dono para três seções obrigatórias.**
   `Objetivo`, `Premissas` e `Fora de escopo` não têm regra nesta versão, e spec sem
   "Fora de escopo" passa no lint — declarado em `rules.yaml`
   (`limite_declarado_spec_secoes`). A F7, que traz a lente adversarial de spec, é o lugar
   natural para fechar, **se** a medição do harness mostrar que a ausência acontece na
   prática. Criar a regra antes de medir seria gate sem evidência de que o defeito existe.
5. **Quatro chaves de `artifacts{}` não têm leitor, e o prompt da F4 pediu três delas.**
   `classification` (herdada da F3), `clarification`, `contract_check` e `task_slicing`:
   escrever `done` nelas não satisfaz gate nenhum, porque os guards leem o par booleano de
   `planning{}`. O §4 do prompt da F4 lista as chaves **e** diz "acrescente só o que tem
   regra nesta fase" — as duas exigências não cabem juntas, e a escolha foi **acrescentar e
   declarar o limite** em `framework/templates/delivery-state.md`, porque a situação de cada
   artefato é o que torna auditável a lista do que foi deliberadamente não gerado
   (`not_required`). A fase que der gate a uma dessas chaves tem de trazer a regra junto.
6. **O achado nº 2 da F3 piorou, e de propósito: são CINCO guards ativos com predicado
   escrito e não exercitado**, não quatro. `PLANNING -> TASKING` entrou na lista porque a
   cadeia do esqueleto sai de `PLANNING` pela **sala de espera**, não direto para `TASKING`
   — que é o comportamento correto para uma entrega com mudança de contrato. Fechar isso
   exige uma **segunda** cadeia de fixture (um ramo Level 3 **sem** contrato, que saia
   direto para `TASKING`), e a F4 não a pediu. O executor imprime a lista nominal em vez de
   fingir cobertura.
7. **`tasks-parallel-disjoint` compara STRING de caminho, não arquivo.** `src/a.py` e
   `./src/a.py` não se cruzam, e `src/` com `src/a.py` também não. É aviso, e o limite está
   declarado — mas a fase que quiser promover a regra terá de normalizar o caminho primeiro.

## Achados da F6 para a fase seguinte decidir

1. **`MERGED_OR_ACCEPTED -> CLOSEOUT` ficou `[pendente: F8]` contra o pedido do roteiro.** O
   §6 do prompt da F6 pedia a aresta ativa com o guard "todas as tasks em done E todos os PRs
   em merged" — que é **verificável nesta versão**. Mas o guard **declarado** na máquina de
   estados é a conjunção disso **com** "follow-ups levantados", e `follow_ups{}` nasce na F8;
   a seção "Fora de escopo" da própria F6 lista closeout e follow-ups como F8, e o `GAPS.md`
   atribui a lacuna à F8. **Ativar meio guard é anunciar o gate inteiro**, então a aresta
   ficou pendente e a contradição está reportada em vez de resolvida em silêncio. A F8 decide:
   ou ativa com o guard completo, ou separa a aresta em duas.
2. **Nove guards ativos têm predicado escrito e NÃO exercitado** — eram cinco. Os quatro
   novos são `WAITING_HUMAN_REVIEW -> IMPLEMENTING_TASK`, `WAITING_HUMAN_REVIEW -> BLOCKED`,
   `MERGED_OR_ACCEPTED -> READY_FOR_IMPLEMENTATION` e (herdado) `PLANNING -> TASKING`.
   Fechar isso exige **cadeias de fixture adicionais** — um ramo com `changes_requested`, um
   com PR `closed`, um com segunda task pendente —, e a F6 não as pediu. O executor imprime a
   lista nominal em vez de fingir cobertura.
3. **`checks/anti-ceremony.sh` não conhece os artefatos da F5 nem da F6.** O `ARTIFACT_KINDS`
   dele tem **cinco** tipos (`classification`, `context-discovery`, `task-card`,
   `implementation-report`, `delivery-dir`), e `human-checkpoint`, `spec`, `contract-check`,
   `pr-description`, `pr-review` e `ai-review` **não** são classificáveis por nome. Na
   prática o `S-01` segue coberto, porque ele proíbe `delivery-dir` e **todos** esses
   artefatos vivem dentro de `.ai/deliveries/` — mas um cenário que **permita** o diretório e
   queira proibir um artefato específico não consegue nomeá-lo. A fase que criar esse cenário
   tem de acrescentar os tipos na mesma entrega.
4. **A seção "Modo de revisão" do ai-review não é cobrada no artefato, e isso é deliberado.**
   Ver `limite_declarado_ai_review_modo_no_artefato`. Uma fase futura que quiser cobrá-la tem
   de resolver primeiro como fazê-lo **sem** empurrar execução Level 3 à fabricação — e o
   caminho provável é cruzar o nível do estado com o artefato, não cobrar a seção por si.
5. **Dois cabeçalhos de seção da `v0.6.0` foram convertidos** de `(OBRIGATÓRIA em Level …)`
   para `(OPCIONAL — obrigatória em …)` em `framework/templates/human-checkpoint.md`, porque
   o gate de saída da F6 exige `grep -rn "OBRIGATÓRIA em L" framework/templates/` vazio. A
   condição foi preservada palavra por palavra, e nenhum verificador, caso de suíte ou
   cenário ancorava naqueles cabeçalhos (conferido por `grep` antes). **O defeito latente que
   isso fechou:** `RE_MARCA_SECAO` do motor **não normaliza** aquela forma, então o
   `titulo_norm` daquelas duas seções carregava o marcador inteiro e nenhuma regra futura as
   encontraria por `secao_por_titulo`.

## Achados da F3 para a fase seguinte decidir

1. **`validate-source.sh` lê `framework/lint/rules.yaml` com `json.load` puro, sem
   detecção de chave duplicada.** Descoberto por acidente: uma prova de mutação
   deliberada inseriu `"classe_isencao": "progressao"` num objeto que já tinha
   `"classe_isencao": "integridade"`, e o check 5 **passou** — `json.load` ficou com a
   última em silêncio. É a mesma classe de defeito que a F3 fechou no leitor do estado
   (`object_pairs_hook`), e aqui ela está aberta **no gate que guarda a honestidade do
   catálogo**: uma chave duplicada em `rules.yaml` pode virar a `severity` ou a `classe`
   de uma regra sem nada acusar. Não foi implementado nesta fase de propósito: fechar com
   `object_pairs_hook` é trivial, mas a trava exigiria caso falsificante, e o check 5 não
   tem mecanismo de fixture de catálogo. **A fase que criar esse mecanismo deve fechar
   isto na mesma entrega.**
2. **Quatro guards ativos têm predicado escrito e não exercitado**, porque a cadeia do
   esqueleto não os atravessa: `CLASSIFIED -> READY_FOR_IMPLEMENTATION`,
   `VERIFYING_TASK -> READY_FOR_IMPLEMENTATION`, `VERIFYING_TASK -> BLOCKED_BY_REGRESSION`
   e `BLOCKED_BY_REGRESSION -> VERIFYING_TASK`. O `checks/walking-skeleton.sh` imprime a
   lista nominal em vez de fingir cobertura. Fechar exigiria uma **segunda** cadeia de
   fixture (um ramo L2 e um ramo com regressão), que a F3 não pediu.
3. **A versão vigente do schema mora em três arquivos** — constante do motor, esqueleto do
   template e `registry.md` — confrontados pelo check 1. O prompt da F3 pedia a declaração
   no registry (item 11) e, ao mesmo tempo, que `grep -rn '"1\.0"' framework/` devolvesse
   "só template e motor". As duas exigências não cabem juntas; a escolha foi **manter as
   três declarações e confrontá-las no gate**, porque três declarações confrontadas é
   diferente de três declarações livres. O dia em que o check 1 deixar de rodar, o drift
   volta.
4. **`BLOCKED_BY_REGRESSION` não tem campo de estado que descreva a regressão.** O guard
   verificável hoje é o **motivo registrado em `open_questions`**, derivado da seção
   "Visibilidade de bloqueio" da máquina de estados. Quando `regressions_detected[]`
   nascer (F8 pelo roteiro), o predicado deve passar a ler o campo — e o guard atual vira
   piso, não contrato completo.

## Achados da F2 para a fase seguinte decidir

1. **`validate.sh` em modo completo não tem alvo no gate.** Ele verifica um repositório
   **filho**; rodado na raiz do framework reprova por `.ai/` inexistente, e num filho
   recém-instalado reprova por `agents-local-filled` (o stub entrega as seções locais com
   placeholder, de propósito). O gate foi conferido com `--root` apontando para um filho
   real construído por `checks/scenario-target.sh`. Enquanto o onboarding não existir
   (F9), não há alvo versionado em que o modo completo feche sozinho.
2. **Regra de contexto não lê `.ai/context/README.md`.** As três regras de conteúdo de
   contexto excluem o `README.md`, que nasce do stub e é índice com placeholders. A via de
   evasão está declarada em `rules.yaml` (`limite_declarado_context_readme`) e tem caso na
   suíte: contexto escrito dentro do `README.md` escapa delas.
3. **Detecção de prosa em comando de verificação é heurística.** Lista fechada de tokens de
   língua portuguesa, declarada no catálogo. Distinguir comando de prosa não é decidível;
   o limite está escrito em vez de fingido.
4. **Cinco mutantes seguem vivos, nominalmente**, com o motivo de cada um no CHANGELOG da
   `v0.3.0`. Dois são equivalentes de verdade; um exige `.ai/deliveries/` ilegível, que
   `chmod 000` não produz quando a CI roda como root.

## Varredura de backlog — 2026-12-07

Confrontei as três camadas de backlog com o que os executores dizem hoje. O que a
varredura mudou neste arquivo está acima, em "Próximo passo", "Pendências da F4" e
"Aberto". O que ela encontrou de novo:

1. **O passo 2 do ritual de release anuncia executor que ele não tem.** A tabela do
   `EVOLUTION.md` atribui "toda mudança tem entrada no `CHANGELOG.md`" ao check 7 (7a).
   Lido o código: **7a afere a classificação das entradas existentes e o bump de
   `breaking` — não afere presença de entrada por mudança.** Instância viva: o commit
   `575428a` alterou `EVOLUTION.md` (arquivo do repo central, e a isenção de CHANGELOG vale
   **só** para este `HANDOFF.md`) sem entrada no CHANGELOG e sem tag, com os 11 checks
   **PASS**. Pelo critério do próprio arquivo — "passo sem executor nomeado é passo que
   depende de alguém lembrar, e essa é a definição de não-gate" — o passo 2 é meio-gate
   anunciado como gate inteiro. O passo 5 está marcado com rigor como "nenhum executor
   possível"; **a assimetria entre os dois é o defeito**, não a ausência da trava.
2. **Os leitores do catálogo com `json.load` puro são QUATRO, não três.** Além de
   `framework/lint/validate-source.sh` (check 5 e check 11b) e `checks/sanity-central.sh`
   (2a), também `framework/lint/check-examples.sh` (check 3). Ver o achado nº 1 da F3, que
   segue aberto: provado nesta varredura num clone descartável — duplicar `"severity"` na
   primeira regra faz `aviso` virar `erro` em silêncio, e a superfície saiu de 16 regras
   para **81**. A trava já existe escrita e testada (`_hook_de_pares`,
   `framework/lint/check-artifacts.py`); o que falta é o **mecanismo de caso falsificante
   de catálogo**, que a F3 declarou como pré-condição e que ninguém criou: o
   `selftest-artifacts.py` cobre o motor, não os checks de fonte.
3. **O backlog com gatilho do `EVOLUTION.md` está preso num nó só.** Cinco dos dez gatilhos
   pedem evidência que **só entrega real produz**, e não existe `.ai/deliveries/` em lugar
   nenhum — o repo central não é consumidor. Todos ficam atrás da **mesma linha não
   executada**: a da F9, em "Aberto". O único item decidível hoje é o harness.
