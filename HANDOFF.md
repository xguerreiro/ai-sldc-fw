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
- **F3 construída, gate verde na máquina local, TAG `v0.4.0` AINDA NÃO CRIADA.**
  `validate-source.sh` com 8 checks: 7 PASS e o **check 4 FAIL apenas porque a tag
  `v0.4.0` não existe** — é o único vermelho, e ele some no instante em que a tag anotada
  for criada. Os outros gates: selftest 0 (182 casos), mutation 0 (137/148 = 92,6%, piso
  85%), install-fixture 0 (8 passos), walking-skeleton 0 (7 passos), e `validate.sh` em
  modo completo 0 contra um filho real montado por `checks/scenario-target.sh`.

## Próximo passo

1. **Conferir e taguear a F3.** Rodar os cinco gates pelo exit code, criar a tag anotada
   `v0.4.0` e empurrar branch e tag **atomicamente**
   (`git push --atomic origin <branch> v0.4.0`). Quem constrói não comita e não tagueia.
2. **Depois**, abrir sessão nova e limpa na raiz deste repositório e colar, na mesma
   mensagem, o `CONVENCOES.md` (o **corrigido** — o §4 ganhou a regra de aninhamento; não
   use cópia antiga) e o prompt da **FASE 04**, ambos de
   `/Users/guerreiro/developer/workspace/ai-delivery-framework/prompts/`.

**Ler APENAS esses dois arquivos daquele diretório.** A §12 proíbe consultar o framework de
origem; explorá-lo contamina a entrega.

### O que a F4 herda como obrigação de saída

O `fixtures/walking-skeleton/GAPS.md` tem **8 lacunas**, e **1 delas é F4**:
`PLANNING -> WAITING_HUMAN_CHECKPOINT`. O gate de saída da F4 exige que essa linha tenha
**desaparecido** do `GAPS.md` — isto é, que a F4 faça o executor reclassificar a travessia
de *fingida* para *coberta*. Lacuna que não some é fase que não terminou. Ver o passo 8 do
ritual de release no `EVOLUTION.md`.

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
- **F9 exige instalar num repositório real que não é o dono do framework** — ver abaixo.
- **F9 exige instalar num repositório real que não é o dono do framework** — é o gate que
  decide a `v1.0.0`, e não há repo para isso aqui.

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

A branch `teste/ci-vermelho` foi apagada local e remotamente depois da prova.

**Diagnóstico, para não ser re-descoberto:** as falhas de "tag é leve" só ocorrem em run
disparado por **push de tag** — o checkout materializa tag anotada como leve nesse caso.
Run de branch nunca mostrou isso, e é por isso que replicar o fetch de branch localmente
não reproduz o defeito. Remédio no `ci.yml`: `git fetch --tags --force origin` antes dos
gates. No run `47170400688` o log mostra `t [tag update] v0.3.0 -> v0.3.0` e o check 4
lendo a tag como anotada: o remédio continua valendo.

### O push atômico foi observado funcionando

Os runs `47170400454` e `47170400688` foram disparados **no mesmo segundo**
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
| 5 passos (F3) | ainda não rodou na CI | — |

Quase todo o acréscimo é `checks/mutation.sh`, que roda a suíte adversarial uma vez por
mutante. O número está aqui porque cada fase acrescenta regras, e cada regra nova
acrescenta chamadas de `achado(...)` — portanto mutantes.

**O crescimento já é mensurável: 109 mutantes × 103 casos na F2 → 148 mutantes × 182 casos
na F3.** Na máquina local o `mutation.sh` da F3 leva cerca de **5 minutos**; na CI, que é
mais lenta, o passo deve ficar na casa dos 7 a 9 min, e o job inteiro perto de 10. **A
decisão está chegando:** amostrar mutantes, paralelizar, ou mover a medição para um gate que
não roda a cada push. Decidir antes de medir seria otimização prematura; decidir depois de o
job passar de 15 min é tarde. **Reavaliar na F4**, com a duração real do primeiro run de
5 passos em mãos.

## Follow-ups da F1 — absorvidos pela F2

- **Push atômico de branch e tag**: entrou no `EVOLUTION.md`, seção "Push de branch e tag
  é atômico", com o motivo medido (dois vermelhos verdadeiros sobre estado transitório).
- **Isenção de CHANGELOG do `HANDOFF.md`**: entrou no `EVOLUTION.md`, seção "Isenção
  declarada: `HANDOFF.md`", e mora **lá** de propósito — isenção que mora no arquivo isento
  é autoconcedida. A isenção não cobre o check 7: este arquivo deixou de citar id de
  decisão sem arquivo em `docs/decisions/`.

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
