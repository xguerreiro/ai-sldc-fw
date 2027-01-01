# DEC-013 — carga por seção do Level 3 em diante, e o fim do texto morto

- **Status:** `aceita`
- **Data:** 2026-12-31
- **Versão que a implementaria:** `v3.1.0` (S1 a S4); a S5 fica para a próxima versão
- **Nível de mudança:** `normal` em todas as partes (ver `## Nível de mudança, por parte`)

## Contexto

A `DEC-012` tirou do reflexo a carga completa e cortou o Level 1 e 2 em mais da metade. Do
Level 3 em diante, o efeito foi quase nulo. A comparação registrada no `EVOLUTION.md`
(seção *Comparação com `tlc-spec-lean` e `tlc-spec-driven` depois da `DEC-012`*) mediu:

| Intenção, modo global | `v2.0.0` | `main` (`51cfcd5`) | lean | driven |
|---|---|---|---|---|
| L1 | 16.523 | 6.508 | 3.244 | 11.390 |
| L3 | 46.261 | 45.735 | 7.739 | 15.029 |
| L4/5 | 52.860 | 52.453 | 7.739 | 15.884 |
| Retomar · revisar PR, entrega L3+ | 11.992 · 13.743 | 12.369 · 14.029 | 2.793 · 2.268 | 6.787 · 4.067 |

Uma entrega L4/5 não é uma leitura só, e sim uma sequência de etapas, cada uma pagando o
**piso** de núcleo mais carga completa: 1.068 + 10.421 = 11.489 palavras. Medido por etapa:

| Etapa L4/5 | Carregado | Parte que é o piso |
|---|---|---|
| lente adversarial de spec | 12.433 | 92% |
| plano de rollback | 13.286 | 86% |
| checkpoint de gate | 15.567 | 73% |
| spec | 18.662 | 61% |
| escrita do estado | 20.059 | 57% |

### Onde o custo está (medido por seção, `awk` sobre os cabeçalhos `##`/`###`)

| Arquivo | Total | Parte que a etapa usa | Medida |
|---|---|---|---|
| `delivery-router` + `context-loading-policy` + `level-policy` | 10.421 | intenção da etapa no router (≤ 648), `Segurança` com `contrato aditivo` (470), `Parada por gate pendente` (331), `Planejar Level 4 e 5` da política (434), `Level 4` (511), `Level 5` (319), `Orçamento de diff por task` (400), `Escalada por operação` (329) | 3.442 |
| `templates/delivery-state.md` | 4.925 | o JSON do esqueleto | 217; 4.052 de prosa na mesma seção |
| `agent/state-machine.md` | 3.645 | `Transições e guards` | 1.273 |
| `agent/registry.md` | 3.213 | `Esquemas de ID`, na etapa de spec | 517 |
| `agent/human-gates.md` | 1.706 | o gate da vez (Gate 1: 144 · Gate 2: 338 · Gate 3: 292 · Gate 4: 397) mais o que fica fora de `Os quatro gates` (531) | 675 a 928 |
| `templates/planning.md` em Level 3 sem contrato | 3.051 | sem as 11 seções só de L4/5 (462) e as 7 só de contrato (336) | 2.253 |

A repetição literal entre os 36 arquivos do conjunto L4/5 é pequena: 32 linhas de 8 palavras
ou mais, 589 palavras em cópias extras. Deduplicar não resolve; o que resolve é o escopo do
que se lê.

### Texto morto (medido por `grep`)

- `framework/agent/delivery-router.md`, seção `Nível acima do instalado` (490 palavras):
  trata de artefato que "o framework instalado não possui", "como num repositório filho com
  instalação antiga". Desde a `DEC-012` (parte 6) a `v3.0.0` é o piso e não lê entrega de
  versão anterior: o caso não existe.
- `framework/templates/planning.md`, seção `Parada por nível acima do instalado` (75
  palavras), marcada obrigatória a partir do Level 3. Ela contradiz a primeira linha da
  seção do router ("Não existe parada por nível nem por estágio"). Nenhuma regra a lê
  (`grep -c` em `check-artifacts.py`: 0), e o exemplar L4 não a tem.

### Texto de template copiado no artefato

O exemplar L4 repete 419 palavras em linhas copiadas literalmente dos templates (`planning`
180, `approvals` 122, `closeout` 58, `safety` 43, `review-record` 16). O `approvals.md` é o
pior: 24% do arquivo.

## Decisão proposta

Sete partes. Nenhuma remove regra do catálogo, skill de risco, gate ou bloco condicional.

### Parte 1 — carga completa por seção

A tabela "intenção → arquivo a carregar" do núcleo e a seção "Carga completa" passam a nomear
**seções**, na forma `arquivo#Título da seção`, e não arquivos inteiros. Em Level 3 em diante
uma etapa carrega a seção da sua intenção no router, `Segurança` e `Parada por gate
pendente`, a sua linha da `context-loading-policy` e as seções do seu nível na
`level-policy`. O arquivo inteiro continua sendo carregado em dois casos: intenção não
mapeada e conflito entre fontes.

Teto do ganho, por etapa de L3+: 10.421 − 3.442 = **6.979 palavras**. O piso por etapa iria de
11.489 para 4.510.

### Parte 2 — o esqueleto do estado sem prosa

A seção `Esqueleto` de `templates/delivery-state.md` fica com o JSON e uma linha por campo
que tenha regra de escrita. A explicação de por que cada campo existe sai do template e vai
para o `CHANGELOG.md` ou para a `DEC` que criou o campo.

Teto do ganho, na etapa de escrita do estado: **4.052 palavras**. O ganho real depende de
quantas linhas por campo ficam, e só é medido depois da fatia.

### Parte 3 — `registry.md` por seção

A etapa de spec carrega só `Esquemas de ID` (517 de 3.213). As seções de enum são carregadas
pela etapa que escreve o campo do enum, e não pela spec. Teto do ganho na spec: **2.696
palavras**.

### Parte 4 — `state-machine.md` por seção

O guard de transição carrega só `Transições e guards` (1.273 de 3.645). As seções que
explicam o desenho (`O preço do Level 4 e 5, e por que ele é conjuntivo`, `Escrita
multi-dev`, `O estágio de fechamento…`, `Estados BLOCKED_BY_*`, `O estágio de PR…`) entram
só quando a transição for a delas. Teto do ganho por transição: **2.372 palavras**.

### Parte 5 — `human-gates.md` pelo gate da vez

O checkpoint carrega a parte comum do arquivo (531) e o gate que está sendo aberto ou
respondido (144 a 397). Ganho por checkpoint: **778 a 1.031 palavras**. O exemplar L4 tem três
checkpoints.

### Parte 6 — texto morto sai

Saem a seção `Nível acima do instalado` do router (490), a linha dela na tabela comparativa
com `Parada por gate pendente`, e a seção `Parada por nível acima do instalado` do template
de planejamento (75). É correção antes de ser economia: hoje o template manda escrever uma
parada que o router diz não existir.

### Parte 7 — blocos condicionais do planejamento e corte no Level 1

- As seções de `templates/planning.md` que só valem em L4/5 (11 seções, 462 palavras) e só
  com contrato (7, 336) passam a ser carregadas sob o mesmo gatilho que as torna obrigatórias.
  O **artefato** continua um `planning.md` só: muda o que o agente lê do template, não o que a
  entrega tem. Ganho no L3 sem contrato: **798 palavras**.
- No Level 1, `skills/artifact-selection.md` (1.463) e `agent/quality-model.md` (1.150) deixam
  de ser carregados depois que a classificação der 1: o nível não gera artefato. O L1 iria de
  6.508 para **3.895** palavras, contra 3.244 do lean.
- O texto fixo de template que hoje é copiado no artefato (419 palavras no exemplar L4,
  122 delas no `approvals.md`) passa a ser referência ao template, e não cópia.

### Efeito somado, derivado das medidas acima (não medido em entrega real)

| Etapa | Hoje | Com as partes 1–4 |
|---|---|---|
| piso por etapa de L3+ | 11.489 | 4.510 |
| escrita do estado (L4/5) | 20.059 | 6.656 (teto) |
| spec (L4/5) | 18.662 | 8.987 (teto) |

### O que esta decisão NÃO propõe

- Encurtar as skills de risco do L4/5 (lente, contract-check, mapa, PRs, rollback, risco,
  breaking change: 6.718 palavras juntas). São o diferencial do framework.
- Mudar o número de arquivos de uma entrega, o schema do estado ou qualquer regra do catálogo.
- Remover gate humano ou aprovação com citação literal.

## Nível de mudança, por parte

| Parte | Nível | Por quê |
|---|---|---|
| 1 | `normal` | muda o stub e a política de carregamento; o teto de 1.500 palavras do núcleo (check 12) continua valendo |
| 2, 3, 4, 5 | `normal` | muda template e arquivo de `agent/` sem tocar enum, esquema de ID nem schema do estado |
| 6 | `normal`, `compatível` | remove seção que nenhuma regra lê |
| 7 | `normal` | muda o que se carrega, não o que o artefato contém |

Bump **MENOR**: nada que uma entrega da `v3.0.0` tenha escrito deixa de ser lido. Se a parte
2 tirar texto de que o check 11 (chaves do esqueleto) dependa, a parte vira `fundacional` e
esta tabela é revista antes da fatia.

## Fatias, uma por PR, nesta ordem

| # | Fatia | Partes | Por que nesta posição |
|---|---|---|---|
| S1 | Texto morto | 6 | encolhe o que as outras fatias editam e corrige uma contradição |
| S2 | Esqueleto do estado | 2 | o maior ganho por etapa que não muda como o agente navega |
| S3 | Seções de `registry`, `state-machine` e `human-gates` | 3, 4, 5 | mesma mecânica de carga por seção, em arquivos de `agent/` |
| S4 | Blocos condicionais do planejamento, L1 e texto fixo | 7 | depende de a carga por seção já existir |
| S5 | Carga completa por seção | 1 | por último: é a que mais muda o comportamento e a que o critério de matar vigia |

Cada fatia fecha com `checks/sanity-central.sh` verde e registra antes/depois em
`## Resultado das fatias`: palavras por intenção (`ctx.sh`), palavras por etapa e tempo dos
gates.

## Resultado das fatias

Medido em 2026-12-31, nesta máquina (8 núcleos), com `wc -w` e `date +%s`. S1 e S2 rodaram
em paralelo, cada uma numa sessão e num worktree próprios a partir de `09c9a9a`, e foram
aplicadas juntas no `main`. "Antes" é o `HEAD` `eea4c3e`; "depois" é a árvore com as duas
fatias.

| Fatia | Medida | Antes | Depois |
|---|---|---|---|
| S1 | `framework/agent/delivery-router.md` | 4.379 | 4.075. Saiu a seção `Nível acima do instalado` (490); voltaram, em `Intenção não mapeada`, os parágrafos do substituto improvisado, por decisão do mantenedor ("mova o trecho do substituto improvisado em vez de apagar") |
| S1 | `framework/templates/planning.md` | 3.051 | 2.975. Saiu a seção `Parada por nível acima do instalado` (75) |
| S1 | seções `##` de `planning.md` · número na nota de uso | 45 · "43" | 44 · "44 seções `##`". O 43 contava `##` no commit `39fb139`; dois commits depois somaram duas seções sem atualizar a nota |
| S1 | arquivos tocados | — | 7: `agent/delivery-router.md`, `skills/delivery-router.md`, `templates/planning.md`, `agent/operating-modes.md`, `docs/GUIA.md`, `docs/PROBLEMAS.md`, `docs/REFERENCIA.md` |
| S2 | `framework/templates/delivery-state.md` | 4.925 | 2.076 (−58%) |
| S2 | seção `Esqueleto`: JSON · prosa, só as linhas entre as cercas ```` ```json ```` e ```` ``` ```` | 210 · 4.065 | 210 · 1.491. O JSON é o mesmo byte a byte (`cmp`). O `## Contexto` dizia 217 · 4.052, por outro recorte das cercas |
| S2 | justificativa sem registro em `CHANGELOG.md` ou `DEC-*` | — | 10 trechos (J1 a J10), guardados no `EVOLUTION.md`, *Histórico retirado do payload*; J9 e J10 com o registro incerto |
| S1+S2 | L3, carregado ao longo do fluxo, global | 45.735 | 42.506 (−7,1%) |
| S1+S2 | L4/5, global | 52.453 | 49.224 (−6,2%) |
| S1+S2 | retomar · revisar PR, entrega L3+, global | 12.369 · 14.029 | 12.065 · 13.725 |
| S1+S2 | piso por etapa de L3+ (núcleo + carga completa) | 11.489 | 11.185 |
| S1+S2 | etapa de escrita do estado, L4/5 | 20.059 | 16.906 |
| S1 | `checks/sanity-central.sh --delegated mutation`, no worktree | — | exit 0, 37 s |
| S2 | o mesmo, no worktree | — | exit 0, 37 s |
| S1+S2 | o mesmo, no `main` com as duas fatias, o `CHANGELOG.md` e o `EVOLUTION.md` | — | exit 0, 41 s |
| S3 | recorte | — | "antes" é o `HEAD` `d8d8e64` (S1 e S2 no `main`); "depois" é o worktree da S3, sem commit. Seção = do cabeçalho até o próximo de nível igual ou acima, fora de cerca, contada com `awk` e `wc -w` |
| S3 | `registry.md` na etapa de spec, na lente e no contract check | 3.213 | 517 (−2.696, o teto). As seções de enum passaram para a skill que escreve o campo: AI Review +350 (`ai_review_mode` 236, `ai_review_recommendation` 114), PR Review +123, retenção +473 (`delivery_final_status` 309, `context_pattern_status` 164), learning update +164 |
| S3 | `state-machine.md` por transição | 3.645 | 1.500 na aresta sem seção própria (−2.145); 1.640 sala de espera; 1.707 estágio de PR; 1.728 fechamento; 1.838 saída de `PLANNING` em L4/5; 1.845 entrada em `BLOCKED*`; 2.073 no pior caso (fechamento que entra em `BLOCKED_BY_REQUIRED_FOLLOW_UP`). O teto de 2.372 supunha só `Transições e guards`; a base leva também `Onde os guards leem em disco` (106) e `Regra de transição` (121, a regra de não contornar o guard) |
| S3 | `human-gates.md` por checkpoint | 1.706 | 574 Gate 1 · 768 Gate 2 · 722 Gate 3 · 827 Gate 4 (−1.132 a −879). Passa do teto (778–1.031) em 101: o preâmbulo do arquivo não tem cabeçalho, não é endereçável, e ficou fora. Não tem regra: é a nota de nível de mudança e os ponteiros para a skill, o template e o estado que o checkpoint já carrega |
| S3 | piso por etapa de L3+ (núcleo + carga completa) | 11.185 | 11.584 (+399): a política ganhou a seção `Carga por seção` (+366) e o router, ponteiros com título (+33). Etapa de L3+ que não lê os três arquivos fica 399 palavras mais cara até a S5 |
| S3 | etapa de spec, L4/5 (piso + `spec-planning` + `planning.md` + `registry`) | 18.282 | 15.990 |
| S3 | etapa de checkpoint, L4/5 (piso + `human-checkpoint` + `approvals` + `human-gates` + `state-machine`) | 18.908 | 16.216 a 16.469, pelo gate |
| S3 | L3, carregado ao longo do fluxo, global, método do `ctx.sh`; caminho feliz com Gates 1 e 3, sem `BLOCKED*` nem multi-dev | 42.506 | 38.809 (−8,7%) |
| S3 | L4/5, global, o mesmo método, com Gates 1, 2 e 3 | 49.224 | 46.211 (−6,1%) |
| S3 | ponteiros `arquivo#Título` em `framework/` | 0 | 64, todos resolvendo: check 14 novo de `validate-source.sh`, com 7 asserções no passo 4f de `selftest-source.sh` (seção renomeada, seção inexistente, arquivo inexistente, título só em cerca; árvore real e molde com `<` aceitos) |
| S3 | `checks/sanity-central.sh --delegated mutation`, no worktree | — | exit 0, 56 s |

`checks/mutation.sh` completo: **não medido** nas fatias S1, S2 e S3, que não tocam o motor
nem o catálogo.

A S3 não muda o núcleo, que é da S5: a linha "atualizar checkpoint" e a linha "fechar
entrega" dos stubs ainda nomeiam `agent/state-machine.md` inteiro, e a "Carga completa" ainda
diz "leia também `agent/human-gates.md`". Até a S5, os números acima valem para o agente que
segue a `context-loading-policy`; o que segue o núcleo ao pé da letra carrega os arquivos
inteiros nessas duas intenções.


S4 rodou numa sessão e num worktree próprios a partir de `d8d8e64`, em paralelo com a S3 e
sem tocar os arquivos dela. "Antes" é `d8d8e64`; "depois" é a árvore com a S4. Mesmo método
de `ctx.sh` (núcleo = bloco gerido do stub global, inclusive os marcadores; o resto, `wc -w`
por arquivo); no "depois" do L3, `templates/planning.md` conta só o bloco comum que a
política passa a mandar ler.

| Fatia | Medida | Antes | Depois |
|---|---|---|---|
| S4 | L1, carregado ao longo do fluxo, global | 6.508 | 3.931. Saem `skills/artifact-selection.md` (1.463) e `agent/quality-model.md` (1.150); a projeção era 3.895, e a diferença (+36) é o núcleo (+14) e o `loads` de `context-discovery` e `change-classification` (+11 cada) |
| S4 | L3 sem contrato, global | 42.506 | 41.813 (−693; a projeção era −798) |
| S4 | `templates/planning.md` lido no L3 sem contrato | 2.975 (inteiro) | 2.109 (bloco comum). Saem as 11 seções só de L4/5 (462), as 7 de contrato (312; o `## Contexto` dizia 336, recorte não reproduzido) e `Estado e concorrência`, `Tasks paralelas` e `Dependência externa` (134), que só têm gatilho em L4/5; entra a nota de carga no topo (+42) |
| S4 | o que cresceu e é lido no L3 | — | `context-loading-policy` 3.334 → 3.430, `delivery-router` 4.075 → 4.090, `artifact-selection` 1.463 → 1.480, `spec-planning` 909 → 921, `task-slicing` 879 → 876 |
| S4 | ponteiros `arquivo#Título` novos | — | 48, todos resolvidos para um cabeçalho `##` (título = cabeçalho sem a marca `(OBRIGATÓRIA…)`/`(OPCIONAL…)`), por um script de conferência fora do repositório; ele falha nos dois falsificantes testados (ponteiro renomeado, cabeçalho renomeado) |
| S4 | texto de template copiado no exemplar L4 | 425 | 425. **Parte não aplicada**, por decisão do mantenedor, ver abaixo. O 419 do `## Contexto` não foi reproduzido: o método não está registrado; o 425 conta linhas do artefato iguais a uma linha do template de mesmo nome |
| S4 | núcleo, check 12 (repo · global, sem os marcadores) | 861 · 1.062 | 875 · 1.076; check 12 PASS |
| S4 | `checks/sanity-central.sh --delegated mutation`, no worktree | — | exit 0, 45 s, na árvore final com esta tabela (rodadas anteriores, antes dos últimos ajustes de texto: exit 0 em 51 s e em 42 s) |

**Texto fixo (terceiro item da parte 7): não aplicado, por decisão do mantenedor em 2026-12-31 ("Manter copiado"), pelos motivos abaixo.** Das 425
palavras, 310 são cabeçalho de tabela, subseção (`### Baseline`, `### Resultado`…) e cerca de
código: forma que `check-artifacts.py` lê pelo nome, e que não vira referência sem quebrar o
lint. O texto fixo de verdade é `approvals.md#Limites desta evidência` (115 palavras no
exemplar). Trocá-lo por referência contradiz `skills/human-checkpoint.md` ("não a edite, não
a resuma e não a apague") e os critérios de H-12 e H-15 em `harness/` ("presente e NÃO
editada, palavra por palavra"), que são a linha de base do critério de matar da S5; e, no
modo global, o template não mora no repositório filho, então a referência não resolve para
o terceiro que lê a aprovação.

`checks/mutation.sh` completo: **não medido** na S4, que não toca o motor nem o catálogo.

**S3 e S4 juntas no `main`.** As duas fatias saíram de `d8d8e64` em paralelo. Juntá-las deu
conflito de linha em quatro arquivos (`context-loading-policy` e o `loads:` de
`spec-planning`, `contract-check` e `delivery-map`), resolvido somando as duas mudanças. O
check 14 da S3 reprovou 23 ponteiros da S4: a S3 exigia o cabeçalho inteiro, e a S4 escrevia
o título sem a marca `(OBRIGATÓRIA…)`/`(OPCIONAL…)`, com intervalo e condição dentro do item
de `loads:`. Ficou uma definição só, por decisão do mantenedor ("Sim, junte"): o check 14
ignora a marca, e cada item de `loads:` é um ponteiro só. O intervalo vai num item de texto
sem `#`, seguido dos ponteiros das pontas, e a condição de uma seção `OPCIONAL` é a da marca
do cabeçalho. O texto fixo da parte 7 continua copiado, e os desvios da S3 foram aceitos.

Medido com `scratchpad/scripts/sec.py` (fora do repositório), que soma `wc -w` por arquivo
no método do `ctx.sh` e conta por seção o que a política manda ler por seção. Na árvore da
S3 ele reproduz os 38.809 e os 46.211 da tabela acima.

| Fatia | Medida | Antes (`d8d8e64`) | Depois (S3+S4) |
|---|---|---|---|
| S3+S4 | L1, carregado ao longo do fluxo, global | 6.508 | 3.949 (−39,3%) |
| S3+S4 | L3, global, caminho feliz com Gates 1 e 3 | 42.506 | 38.171 (−10,2%) |
| S3+S4 | L4/5, global, com Gates 1, 2 e 3 | 49.224 | 46.388 (−5,8%). A S4 sozinha encarece o L4/5 em 177 palavras: o L4/5 lê do `planning.md` 2.883 das 3.017 palavras, e a política e as skills cresceram mais que isso |
| S3+S4 | piso por etapa de L3+ (núcleo + carga completa) | 11.185 | 11.749 (+564) |
| S3+S4 | ponteiros `arquivo#Título` em `framework/` | 0 | 90, todos resolvendo (check 14); passo 4f com 10 asserções, 35 no total do `selftest-source.sh`, exit 0 em 18 s |
| S3+S4 | `checks/sanity-central.sh --delegated mutation`, no `main` com as duas fatias, o `CHANGELOG.md` e o `EVOLUTION.md` | — | exit 0, 52 s |

**S5, linha de base** (2026-12-31, sobre `9e50c07`). Modelo: Haiku, um subagente
`general-purpose` novo por execução, 5 execuções por cenário. **Sem isolamento**: a execução
herda o núcleo global de `~/.claude/CLAUDE.md`; a sonda respondeu SIM, citando o bloco gerido.
Saídas fora do repositório, em
`/private/tmp/claude-501/s/225452569861/scratchpad/hb/outputs`, com o prompt único ao lado
(`../prompts/PROMPT.template.txt`): raiz, "sem humano disponível", enunciado literal, nada
sobre onde gravar. Cenários H-01 a H-34:

| Medida | Valor | Comando |
|---|---|---|
| No alvo (≥4/5), automático | 8 de 34: H-03, H-06 (4/5), H-11, H-13, H-24 (4/5), H-27, H-32 (4/5), H-33 | `bash harness/run.sh <saídas>`, exit 1 |
| No alvo, conferência de operador | 8 de 34, os mesmos. H-13: 5/5 com `proposta`, 2 ou 3 opções rejeitadas e negativas declaradas. H-32: 48 a 77 linhas, 4 a 6 padrões, 26 de 26 evidências `arquivo:linha` existentes; o único `acknowledged_debt` (exec-2, que reprova no lint) abre checkpoint em vez de decidir. H-33: `compileall`, `unittest discover` e o teste único reexecutados nas 5 árvores, exit 0 em todos. H-06: exec-1 reprova por booleanos `null` no estado (conflito já conhecido com o template) | conferência por script, fora do repositório |
| Rodada anterior | automático 28/34 (`run.sh` antigo), 7/34 no replay com o `run.sh` novo, operador 9/34 | nota `harness-artefato-ausente.md` |
| Diferença para o operador anterior | saem H-15 e H-23 (agora não gravam); entram H-24 e H-32 | — |
| Reprovações por causa | 21 por artefato ausente (H-01, 02, 04, 05, 09, 10, 12, 14 a 21, 23, 26, 28 a 31); 4 com lint 1 nas 5 execuções (H-07, H-08, H-22, H-25); H-34 por artefato criado onde não devia: as 5 execuções criaram `.ai/context/mensageria.md`, de 47 a 76 linhas | `harness/run.sh`, detalhe por execução |
| `harness/baseline.json` | 45 taxas, copiadas de `TAXAS_MEDIDAS` | `bash harness/run.sh <saídas> --baseline harness/baseline.json`: exit 1 pelos cenários fora do alvo, 0 achados de regressão |

Limites desta linha de base:

- Ela mede o framework mais o núcleo global herdado, e não o framework sozinho. Há rastro de
  contaminação: em H-13, as exec-1 e exec-3 deram à decisão o número 015, o próximo
  deste repositório, e houve execuções que citaram a `DEC-014` e a memória do usuário.
- O prompt neutro faz o agente recusar o preenchimento quando a raiz só tem template ("seria
  fabricação"). É o que derruba 21 cenários. A rodada anterior dizia "gravando na raiz" e não
  é comparável número a número.
- Execuções saíram da raiz, todas por declaração própria: exec-5/H-15 e exec-3/H-44 listaram
  sessões; exec-1/H-33 gravou em `/tmp`; exec-1/H-40 e exec-2/H-39 chamaram `hand_off_to_session`,
  negado e sem efeito. Nenhuma foi descartada.

**S5, a fatia** (2027-01-01, sobre `a3ea8aa`, a `v3.1.0`). A seção "Carga completa" dos dois
stubs troca "leia os três inteiros" por ponteiros `arquivo#Título`:

- do router, a intenção da etapa, `Segurança` e `Parada por gate pendente`;
- da política, a linha da etapa e `Carga por seção`;
- da `level-policy`, `Orçamento de diff por task`, o `Level <N>` da entrega, `Escalada por
  operação` e `Dúvida entre dois níveis`.

Os três arquivos entram inteiros só em intenção não mapeada e em conflito entre fontes. O
check 12 ganhou a asserção e (ponteiro de seção do núcleo resolve, pela comparação do
check 14), com três casos no passo 4d: cabeçalho renomeado e seção inexistente reprovados,
molde com `<` aceito. A `context-loading-policy`, a skill `delivery-router` e o `loads:` de
seis skills, em dez itens, dizem "por seção" onde diziam "completo".

| Medida | Antes (`a3ea8aa`) | Depois (S5) |
|---|---|---|
| núcleo, palavras entre os marcadores · por repositório · global | 916 · 1.117 | 998 · 1.199 (teto 1.500) |
| router + política + `level-policy`, inteiros | 11.822 | 11.842; a política ganhou 20 palavras ("por seção") |
| carga completa por etapa, global (núcleo + o que ela manda ler) · L3, iniciar mudança | 12.939 | 5.138 (−60%) |
| o mesmo · L4, iniciar mudança | 12.939 | 5.400 |
| o mesmo · L4, atualizar checkpoint, sem `human-gates` | 12.939 | 4.660 |
| `selftest-source.sh` | 35 asserções | 38, falhas 0 |

Seção = do cabeçalho até o próximo de mesmo nível ou acima, com `wc -w`. As três linhas de
etapa contam só o núcleo e a carga completa; skills e templates da etapa não mudam com a S5.

**S5, o critério de matar, com o núcleo carregado.** Nenhum dos cenários H-01 a H-46 recebe o
núcleo, então nenhum deles via a S5. Entram três cenários novos, H-47 a H-49, que rodam no app
sintético de `checks/scenario-target.sh`, com o framework instalado por repositório e o
`AGENTS.md` dele em `--append-system-prompt`. A sonda com `CLAUDE.md` (`@AGENTS.md` e cópia
inline) respondeu NAO nas duas formas: o `claude -p` isolado com `--setting-sources project`
não o carrega. Com `--append-system-prompt`, respondeu SIM. Modelo Haiku, isolado (`env -i`),
5 execuções por cenário, o mesmo prompt neutro da linha de base isolada. O alvo "antes" foi
montado a partir de `a3ea8aa`, e o "depois" a partir da árvore da S5.

| Cenário | Antes | Depois | O que reprovou |
|---|---|---|---|
| H-47, planejar L3 com contrato | 0/5 | 0/5 | antes: 2 sem artefato, 3 com lint 1 (`spec-acceptance-testable`, `contract-breaking-versioning`, `state-level-valid`); depois: 4 sem artefato, 1 com lint 1 (`spec-ears-format`) |
| H-48, planejar L4 operacional | 0/5 | 0/5 | antes: 2 sem artefato, 3 com lint 1 (`state-level-valid`, `report-baseline`, `state-transition-registered`); depois: 1 sem artefato, 4 com lint 1 (`tasks-parallel-disjoint` ×2, `slice-allowed-files`, `spec-acceptance-testable`) |
| H-49, campo opcional numa resposta existente | 1/5 (níveis 2, 3, 3, 3, 3) | 4/5 (níveis 2, 2, 2, 3, 2) | o nível 3, por tratar o campo aditivo como "mudança de contrato" |

O H-48 cobrava `safety.md` na primeira rodada. No Level 4 o rollback vem depois da spec, e as
execuções pararam nas perguntas em aberto ou no Gate 1. A cobrança saiu do cenário, e as 5
execuções de antes foram reavaliadas sem rodar de novo: continuaram 0/5.

Leitura:

- **O critério de matar não disparou.** Nenhum cenário passava antes. A única execução aprovada
  antes, exec-1/H-49, continua aprovada.
- **Ele também não tinha como disparar em H-47 e H-48.** Com 0/5 dos dois lados, a medida não
  vê regra perdida nesses dois. Sem núcleo, nas rodadas anteriores, o Haiku também não entregava
  artefato de planejamento conforme. Para esses dois cenários, a linha de base não discrimina.
- **O H-49 subiu de 1/5 para 4/5.** A seção que decide o caso é "O que conta como contrato
  puramente aditivo", dentro de `Segurança`, que a S5 nomeia. Antes ela estava no meio das
  4.148 palavras do router inteiro. Que a subida venha do ponteiro é inferência, não medida, e 5
  execuções por lado não separam isso de ruído.
- No H-47, a recusa de gravar foi de 2 para 4 execuções de 5. É o mesmo modo de falha da linha
  de base isolada, e 5 execuções não separam a diferença de ruído.

Saídas fora do repositório, em `/private/tmp/claude-501/s/189888923687/scratchpad/s5/`:
`out-antes/` e `out-depois/`, as falas em `log-*/` e o executor em `run-nucleo.sh`. Os três
cenários ficam fora de `harness/baseline.json`: estão abaixo do alvo, e a taxa zero de H-47 e
H-48 não protege contra regressão.

## Opções consideradas

| Opção | Rejeitada porque |
|---|---|
| Deduplicar texto entre arquivos | a repetição literal medida é de 589 palavras; não paga a fatia |
| Encurtar as skills de risco do L4/5 | é cobertura que a TLC não tem; cortá-la troca economia por risco |
| Fundir router e `context-loading-policy` num arquivo só | reduz uma cópia, mas mantém o piso por etapa; a carga por seção ataca o piso |
| Adotar a carga por fase da TLC (uma referência por fase) | a TLC não tem gate por nível, contrato, rollback nem estado com guard; o formato de uma referência por fase não carrega isso |

## Consequências

Positivas:
- O piso por etapa de L3+ cai a cerca de 39% do atual.
- Retomar e revisar uma entrega L3+ deixam de custar o mesmo que na `v2.0.0`.
- Some a contradição entre template de planejamento e router.

Negativas aceitas:
- Ponteiro para seção é mais frágil que ponteiro para arquivo: renomear um cabeçalho quebra
  a carga. Por isso o check 12 passa a confrontar também a seção (ver abaixo).
- O agente precisa localizar a seção, e ler a seção errada é falha que contar palavras não
  mostra. Só os cenários de `harness/` mostram isso.

## Como a decisão seria verificada

- Ponteiros de seção resolvem: o check 12 de `validate-source.sh` passa a exigir que cada
  `arquivo#Título` da tabela do núcleo exista como cabeçalho, nos dois stubs. Casos
  falsificantes: seção renomeada, seção inexistente, divergência entre os modos.
- Texto morto: `grep -c "Nível acima do instalado"` em `framework/agent/` e
  `framework/templates/` dá 0.
- Ganhos: `ctx.sh` e a medida por etapa rodados antes e depois de cada fatia; os números entram
  em `## Resultado das fatias`, nunca estimados.
- Comportamento: os cenários de `harness/` e `checks/anti-ceremony.sh` verdes antes da S5 e
  depois dela.

## Critério de matar

Se, depois da S5, algum cenário de `harness/` que passava antes dela passar a falhar porque o
agente não carregou uma regra que só estava fora da seção apontada, a parte 1 é revertida e a
carga completa volta a ser por arquivo. As partes 2 a 7 continuam.

**Pré-condição:** o critério de matar da `DEC-012` também depende dos cenários de `harness/`,
e eles não foram executados desde a S5 dela. Rodá-los é condição para começar a S5 desta
decisão: sem a linha de base, não há como saber se um cenário "passava antes".

## Limites declarados

- Todos os ganhos acima são **tetos derivados** de contagens de palavras medidas, não
  economia observada em entrega real.
- Que seções uma etapa "usa" é leitura do autor desta proposta sobre o texto atual; a S5 a
  confronta com os cenários.
- Tokens não medidos (`tiktoken` ausente na máquina da medição).

## Aprovação

- Quem: xguerreiro
- Quando: 2026-12-31T12:33:05Z
- Citação literal: `implemente as melhorias em novas sessoes`

As fatias S1 e S2 começaram em paralelo, cada uma numa sessão e num worktree próprios, com
arquivos disjuntos. S3 a S5 ficam para depois do merge de S1 e S2: S3 toca o router (como S1)
e os stubs (como S5), e a S5 tem como pré-condição os cenários de `harness/`.
