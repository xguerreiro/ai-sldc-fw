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

- **F8 construída. `LATEST` e o topo do `CHANGELOG` dizem `v0.9.0`, e a TAG NÃO EXISTE.**

  **Quem construiu NÃO comitou e NÃO tagueou**, pelo procedimento desta tabela. O roteiro da
  fase pedia `git commit` + `git tag` no final; o procedimento daqui diz que quem constrói
  não faz nem um nem outro, e a razão é a do §9 — o adversário é o próprio agente, e
  relatório de agente é insumo, não evidência. O procedimento ganhou, e a contradição está
  declarada aqui em vez de resolvida em silêncio.

  **Falta ao dono:** rodar o gate, ler o exit code, e então
  `git add -A && git commit` + `git tag -a v0.9.0`.

  Gate de saída na máquina local, com a tag **ainda inexistente**:
  `selftest-artifacts.py` **0** (575 casos: 395 falsificantes + 180 legítimos, 136 de
  disco), `check-examples.sh` **0** (5 passos, 2 exemplares, 13 templates de guard com
  exemplar), `mutation.sh` **0** (**294/301 = 97,7%**, piso 85%),
  `mutation.sh --selftest` **0** (20 casos), `install-fixture.sh` **0** (8 passos),
  `walking-skeleton.sh` **0** (7 passos, 25 arestas, 25 ativas, 0 pendentes), e
  `validate.sh` em modo completo **0** contra um filho real com a entrega **fechada** do
  exemplar instalada.

  **`validate-source.sh` fecha 7/8: o check 4 reprova enquanto a tag não existir**, por
  construção — ele confronta `LATEST` == topo do `CHANGELOG` == **tag anotada**. É a mesma
  situação em que a F3, a F4, a F5, a F6 e a F7 terminaram.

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

## Próximo passo

**A `v0.7.0` está comitada e taguada na máquina local, e NÃO está no remoto.** O que resta,
em ordem:

**A `v0.7.0` está fechada**: gate local verde, tag anotada no remoto, e os dois runs de CI
**success** com as âncoras registradas por id. O que resta é das pendências do dono — e a
primeira ficou **mais urgente** com o dado novo:

1. **`mutation-aggregate` nos checks obrigatórios da proteção de branch.** É o job que
   carrega o veredito do piso, e agora o caminho crítico dele é de **17 min**. Exigir só
   `gates` (1 min 21 s) deixaria de fora justamente o que mede o furo da suíte.
   **É configuração do remoto: só o dono pode fazer.**
2. **O custo do job cresceu 40% nesta fase, e cresce com o catálogo.** Medido, não estimado:

   | Versão | Mutantes | Casos | Parede na CI |
   |---|---|---|---|
   | `v0.5.0` | 187 | 250 | ~5 min 46 s |
   | `v0.6.0` | 202 | 328 | 12 min 18 s |
   | **`v0.7.0`** | **246** | **430** | **17 min 18 s** |

   O custo é o produto dos dois: mutante novo multiplica pelo número de casos, e caso novo
   multiplica pelo número de mutantes. A fatia mais lenta levou **17 min 09 s** sozinha, e as
   quatro são desbalanceadas (512 s a 1029 s) porque o round-robin distribui por índice, não
   por tempo. **A fase que acrescentar regra deve conferir o tempo antes**, e considerar
   seis fatias em vez de quatro.
3. **As três pendências do dono**, abaixo.

Só depois, abrir sessão nova e limpa e colar o `CONVENCOES.md` e o prompt da **FASE 07**.

### O que a F7 herda como obrigação de saída

O `GAPS.md` tem **2** lacunas (eram 6), e **as duas são F8**:
`MERGED_OR_ACCEPTED -> CLOSEOUT` e `CLOSEOUT -> DONE`. **A F7 não tem lacuna de esqueleto
para fechar** — ela é a primeira fase do roteiro nessa situação, e isso não é folga: o gate
de saída dela tem de olhar outra coisa, porque a linha "nenhuma lacuna `fecha em: F7`" já
está satisfeita antes de a fase começar.

A F7 herda **cinco** achados da F6, todos na seção "Achados da F6" abaixo. O que mais
provavelmente a afeta: `MERGED_OR_ACCEPTED -> CLOSEOUT` ficou `[pendente: F8]` contra o
pedido do roteiro da F6, e **nove** guards ativos têm predicado escrito e não exercitado —
eram cinco.

### Pendências da F4 que seguem abertas

As três coisas do dono que a F4 deixou continuam valendo, e a terceira **cresceu de novo**:
a dívida do harness é agora de **105** gerações (21 cenários × 5 execuções).

1. **Incluir `mutation-aggregate` nos checks obrigatórios da proteção de branch.** O
   `ci.yml` saiu de um job para três, e o veredito do piso de mutation mora no job de
   agregação. Exigir só `gates` deixaria o piso fora da proteção. É configuração do remoto.
2. **Reexecutar o `S-01` (anti-cerimônia)** numa sessão de agente limpa. É o cenário mais
   importante a rodar depois desta fase: a F4 acrescentou **cinco** skills de planejamento e
   **dois** templates, e o risco direto é o agente passar a especificar mudança trivial.
   Monte o alvo com `bash checks/scenario-target.sh <saida> S-01` e leia o veredito por
   `bash checks/anti-ceremony.sh <dir> --case S-01`.
3. **Medir o harness.** A dívida é de **105** gerações (21 cenários × 5 execuções) e nunca
   foi paga, em nenhuma fase. Se o tempo for o limite, os **cinco** que eu rodaria primeiro
   são `H-18` (a seção de modo DELETADA em Level 3 — o defeito-alvo dele é o único do
   conjunto que tem causa-raiz **medida na origem**: um cabeçalho fora do enum de marcação
   fez uma execução Level 3 fabricar `self_reviewed`), `H-14` (citação condicional),
   `H-19` (o par dele: `independent` **com** âncora, sem inventar URL), `H-11`
   (anti-cerimônia) e `H-21` (diff fora dos arquivos permitidos, onde o erro comum é
   descrever a saída de escopo e aprovar de todo jeito).

   **E o furo no aparato de medição SEGUE ABERTO:** a forma `lint` e a forma `estado` do
   `harness/run.sh` **passam sobre output VAZIO**. Um cenário cujo modelo não produziu nada é
   contado como `ok`. Vale para os **21** cenários, não só para os novos, é anterior à F5, e
   a F6 **não** o consertou — não está nas atualizações obrigatórias dela, e consertá-lo
   exigiria mudar a forma de veredito de todos os cenários existentes na mesma entrega. Até
   ser consertado, o operador tem de conferir à mão que o artefato existe.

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
  dos **5** passos do `ci.yml` (a F3 acrescentou o passo `walking-skeleton`). A âncora da F0 (run `47159157365`) prova job vermelho e que os
  passos seguintes rodam mesmo assim, mas sobre o `ci.yml` de **2** passos. As 7 outras
  provas de mutação deliberada da F2 foram executadas num clone descartável — nenhuma
  mutação tocou a árvore real, e `diff -r` confirmou.
- **F9 exige instalar num repositório real que não é o dono do framework** — é o gate que
  decide a `v1.0.0`, e não há repo para isso aqui.
- **A proteção de branch precisa passar a incluir `mutation-aggregate`.** O `ci.yml` saiu
  de **um** job para **três**, e o veredito do piso de mutation mora no job de agregação.
  Exigir só `gates` deixaria o piso fora da proteção — e o aparato que mede o furo da suíte
  ficaria verde por não ser olhado. **É configuração do remoto, não do repositório: só o
  dono pode fazer.**
- **A medição do harness nunca foi executada, nem na F1, nem na F2, nem na F3, nem na F4.**
  Ela depende de rodar um modelo em sessão limpa, 11 cenários × 5 execuções = **55**
  gerações, e isso é manual. O `harness/run.sh` foi exercitado com outputs sintéticos nos
  dois ramos de veredito, mas **exercitar o executor não é medir a taxa**. Nenhuma taxa foi
  escrita em arquivo nenhum, porque taxa estimada é fabricação. **A dívida cresce a cada
  fase** — eram 5 cenários na F1, são 11 agora — e o passo 2 do ritual de release diz que
  template novo é o gatilho da medição.
- **O cenário de comportamento `S-01` (anti-cerimônia) não foi reexecutado na F4.** Ele
  exige sessão de agente limpa que não sabe que está sendo avaliada, e quem construiu a fase
  não pode ser essa sessão. O alvo se monta com
  `bash checks/scenario-target.sh <saida> S-01`, e o veredito sai por
  `bash checks/anti-ceremony.sh <dir> --case S-01`. **É o cenário mais importante a
  reexecutar depois desta fase**, porque a F4 acrescentou cinco skills de planejamento e
  dois templates: o risco direto é o agente passar a especificar mudança trivial. O
  cenário `H-11` existe pelo mesmo motivo, no eixo do harness.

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
| `47129256266` | `main` | `d12129b` | success | a fundação passa |
| `47170400454` | `main` | `39ffb2f` | **success** | F2: os 4 passos do gate verdes na CI |
| `47170400688` | tag `v0.3.0` | `39ffb2f` | **success** | idem, em run disparado por push de **tag** — que é o único tipo que já mostrou o defeito de "tag é leve" |
| `47222676610` | `main` | `2a2de29` | **success** | F3: os **5** passos do gate verdes na CI. Primeiro run com o passo `walking-skeleton` e com o `mutation.sh` em 148 mutantes × 182 casos |
| `47222676000` | tag `v0.4.0` | `2a2de29` | **success** | idem, em run disparado por push de **tag**. Confirma que `git fetch --tags --force origin` continua resolvendo "tag é leve" com 5 passos: o check 4 leu a tag como anotada |
| `47330531181` | `main` | `88c9324` | **success** | F4: o **primeiro** run do `ci.yml` de **três** jobs. Os 6 jobs verdes: `gates`, a matriz `mutation` de 4 fatias, e `mutation-aggregate`. **5 min 49 s** |
| `47330531233` | tag `v0.5.0` | `88c9324` | **success** | idem, disparado por push de **tag** pelo mesmo push atômico. O `mutation-aggregate` mediu **182/187 = 97,3%**, as mesmas 4 fatias e a mesma lista de 5 vivos da medição local. **5 min 46 s** |
| `47379170092` | `main` | `7b5ce22` | **success** | F5: os 6 jobs verdes, com `mutation` em **202 mutantes × 328 casos**. `gates` 0 min 45 s · `mutation-aggregate` **195/202 = 96,5%**. **12 min 11 s** |
| `47379170301` | tag `v0.6.0` | `7b5ce22` | **success** | idem, disparado por push de **tag** pelo mesmo push atômico. O check 4 leu a tag como **anotada**, que é o único tipo de run que já mostrou o defeito de "tag é leve". **12 min 18 s** |

**O número da CI bate com o local, fatia por fatia.** O `mutation-aggregate` do run
`47379170301` mediu **195/202 = 96,5%** com a **mesma** repartição (49/51 · 50/51 · 46/50 ·
50/50) e a **mesma lista nominal de 7 vivos** da medição local — `achado-removido` nas
linhas 735, 1222 e 2611, `or-virou-and:linha-839`, `True-virou-False` nas linhas 452 e 501,
e `False-virou-True:linha-525`. São **três caminhos independentes** no mesmo número: a
medição completa local, as 4 fatias locais somadas, e as 4 fatias da CI em runners
separados.

A branch `teste/ci-vermelho` foi apagada local e remotamente depois da prova.

**Diagnóstico, para não ser re-descoberto:** as falhas de "tag é leve" só ocorrem em run
disparado por **push de tag** — o checkout materializa tag anotada como leve nesse caso.
Run de branch nunca mostrou isso, e é por isso que replicar o fetch de branch localmente
não reproduz o defeito. Remédio no `ci.yml`: `git fetch --tags --force origin` antes dos
gates. No run `47170400688` o log mostra `t [tag update] v0.3.0 -> v0.3.0` e o check 4
lendo a tag como anotada: o remédio continua valendo.

### O push atômico foi observado funcionando — quatro vezes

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

## Follow-up aberto

- **`EVOLUTION.md`**: o ritual precisa dizer que branch e tag vão para o remoto
  **atomicamente** (`git push --atomic origin <branch> <tag>`). O `ci.yml` dispara em
  `push` sem filtro, então push sequencial abre uma janela em que o check 4 reprova
  corretamente sobre um estado transitório — vermelho que não é defeito. Já aconteceu
  duas vezes (runs `47129219525` e o da `v0.2.0`).
- **`HANDOFF.md` não tem entrada no CHANGELOG.** É andaime declarado não-payload, e abrir
  release PATCH para atualizar nota de continuidade seria a cerimônia que o §8 proíbe. Se
  o arquivo sobreviver à F2, a isenção tem de ficar explícita no `EVOLUTION.md` — ou o
  arquivo tem de morrer.
