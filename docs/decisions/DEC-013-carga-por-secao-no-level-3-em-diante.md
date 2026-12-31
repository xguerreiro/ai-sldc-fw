# DEC-013 — carga por seção do Level 3 em diante, e o fim do texto morto

- **Status:** `aceita`
- **Data:** 2026-12-31
- **Versão que a implementaria:** `v3.1.0`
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

`checks/mutation.sh` completo: **não medido** nas fatias S1 e S2, que não tocam o motor nem o
catálogo.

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
