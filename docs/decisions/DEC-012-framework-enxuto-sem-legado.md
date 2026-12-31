# DEC-012 — framework enxuto: núcleo autossuficiente, artefatos fixos por nível e nenhum legado

- **Status:** `aceita`
- **Data:** 2026-12-30
- **Versão que a implementaria:** `v3.0.0`
- **Nível de mudança:** `fundacional` (bump **MAIOR**): remove leitura de formato antigo,
  remove regra do catálogo e muda quais arquivos uma entrega tem.

## Contexto

O framework nunca foi pilotado em produção. Não existe repositório filho com entrega real a
preservar, e mesmo assim o payload paga o custo de três coisas que só se justificariam com
adoção: **contexto carregado por reflexo**, **artefatos que crescem com o número de tasks** e
**compatibilidade com formatos anteriores**.

A comparação com `tlc-spec-lean` 3.4.0 e `tlc-spec-driven` 5.1.0 (tech-leads-club/agent-skills)
mostrou a direção oposta: o lean foi de 4 fases para 3, removeu `checks.md`, os scripts de prova
e o `lessons.py`, e cabe num `SKILL.md` de 1.340 palavras cujas regras "valem mesmo que nenhuma
referência seja lida". Uma feature lá tem 3 arquivos (`request`, `plan`, `review`), qualquer que
seja o número de fatias.

### Medições (2026-12-30, nesta máquina, `wc -w` e `date +%s`, gates em sequência)

| O quê | Medido |
|---|---|
| Carregamento obrigatório em **qualquer** intenção (`CLAUDE.md` 629 + `delivery-router` 4.575 + `context-loading-policy` 3.420 + `level-policy` 2.660) | **11.284 palavras** |
| Somado por "iniciar mudança" (`context-discovery`, `change-classification`, `artifact-selection`, `quality-model`) | **+3.784 palavras** |
| Payload `.md`: `agent/` · `skills/` · `templates/` | 24.262 · 21.550 · 12.815 palavras |
| Citações de versão (`vX.Y.Z`) dentro de `agent/` e `skills/` | 35 linhas |
| Ênfase em caixa alta (`NÃO`, `NUNCA`, `SEMPRE`, `OBRIGATÓRIO`) em `agent/` e `skills/` | 45 ocorrências |
| `validate-source.sh` | 49 s |
| `selftest-artifacts.py` | 46 s |
| `checks/selftest-source.sh` | **241 s** — cada caso roda o `validate-source.sh` **inteiro** num clone |
| `check-examples.sh` · `install-fixture.sh` · `walking-skeleton.sh` · `migration.sh` · `mutation.sh --selftest` | 1 · 6 · 1 · 1 · 1 s |
| `checks/mutation.sh` completo | ~17 min — **declarado** no cabeçalho de `checks/sanity-central.sh`, **não** medido aqui |

### Pegada do legado (medida por `grep`/`wc -l`)

| Peça | Tamanho |
|---|---|
| `framework/lint/migrate-artifacts.py` | 355 linhas |
| `checks/migration.sh` | 280 linhas |
| `fixtures/migration/` | 32 arquivos |
| `framework/lint/check-artifacts.py` — `LEGADO_PARA_CONSOLIDADO`, regra `artifacts-legacy-layout`, fallbacks "consolidado **ou** legado" | 28 linhas marcadas |
| `framework/lint/selftest-artifacts.py` — casos `legado/*` | 35 linhas, 8 casos |
| Prosa de payload sobre formato antigo / `v1.1.0` | 14 linhas em 12 arquivos |
| Gancho de migração do `install.sh` (`migrations/<de>_to_<para>.sh`) e `migrations/README.md` | sem nenhuma migração existente |

### Artefatos por entrega (derivado das regras, **não** medido em entrega real)

| Nível | Hoje (`artifact-selection.md`, `level-policy.md`) |
|---|---|
| 1 | 0 |
| 2 | 3 — `intake`, task card, relatório de implementação |
| 3 | ~`5 + 2×tasks + PRs + gates` — com 3 tasks e 1 PR, ~11 |
| 4/5 | o de 3 + `safety` + `approvals` |

A única entrega completa em disco é a fixture legada, com 19 arquivos (`DEC-010`).

## Decisão proposta

Sete partes. As partes 1 a 5 mudam como o agente trabalha; as partes 6 e 7 mudam o custo de
manter o framework.

### Parte 1 — núcleo autossuficiente

O bloco gerido de `AGENTS.md` vira o **núcleo**: as regras invariantes, a tabela de níveis com o
orçamento de diff e uma tabela "intenção → arquivo a carregar". Teto de **1.500 palavras**,
verificado por check. O núcleo é a única coisa carregada sempre. `delivery-router`,
`context-loading-policy` e `level-policy` completos passam a ser carregados **só** a partir do
Level 3 ou ao abrir gate.

### Parte 2 — o runtime não conta a própria história

Justificativa, histórico de versão e "o que a `vX` mudou" saem do payload e vão para `DEC-*`,
`CHANGELOG.md` e `EVOLUTION.md`. A instrução fica no imperativo. A ênfase em caixa alta cai para
o mínimo: negrito em uma regra por seção, só onde há risco real. Um check passa a reprovar
citação de versão dentro de `framework/agent/` e `framework/skills/`.

### Parte 3 — artefatos fixos por nível, não por task

| Nível | Proposto |
|---|---|
| 1 | 0 |
| 2 | **1** — `intake.md` enxuto, do começo ao fim: classificação, a fatia e, no fim, baseline e resultado; a revisão continua |
| 3 | **3 fixos durante a entrega** — `planning` (classificação, fatias, respostas do usuário e aprovações como **linhas**), `delivery-state`, `review-record` — **mais o `closeout` no fechamento** |
| 4/5 | os de 3 + `safety` + `approvals` quando o gate exigir âncora externa |

O task card vira uma linha da tabela `## Fatias`: a task, os `REQ` que ela fecha, os arquivos
permitidos, o que fica fora de escopo e a verificação. A tabela mora no `planning.md` a partir do
Level 3 e no `intake.md` no Level 2. As regras do task card passam a ler a linha.

O relatório de implementação vira a mensagem do commit da fatia mais uma seção `Verificação` por
task no **mesmo arquivo da tabela `## Fatias`** (`planning.md` a partir do Level 3, `intake.md` no
Level 2), com o baseline e o diff planejado contra o real. As duas regras do relatório mudam de
alvo e continuam valendo. (A forma aprovada era o `review-record`; ver a revisão abaixo.)

A partir do Level 3 o `intake` deixa de ser arquivo: classificação, premissas e consumidores
externos entram no `planning.md`. A seção `Artefatos não gerados` deixa de existir em qualquer
nível: a ausência do arquivo é o estado correto de uma fase pulada.

### Parte 4 — estado derivado da evidência

Cada fatia termina num commit que nomeia a fatia e os `REQ` que fecha. O `delivery-state.json`
guarda só o que o git não sabe: nível, gates, aprovações e follow-ups. O `closeout.md` **fica**:
o estado é transitório e é apagado no fechamento, e o closeout é o resumo durável que vai para o
`_archive/` no lugar do diretório da entrega. Retomar uma entrega passa a ser ler o estado mais o `git log`, e a
regra de conflito é "commit é fato, nota é intenção".

Nenhuma das sub-fatias S3a–S3d tratou esta parte. Ela foi implementada depois da S4, numa
fatia própria (P4), na forma registrada em `## Aprovação`:

- saem do estado os nove campos que repetem a linha de fatia, a seção de verificação ou
  `prs.*.tasks`: `diff_budget{}` e `tasks.*.{title, requirements, blocked_by,
  definition_of_ready, diff_budget_expected_files, diff_budget_exceeded,
  incidental_findings, pr}`. O item de task fica com `status`, `contains_breaking_change` e
  `task_issue`. O `status` fica porque o git só sabe `done`, e o motor de lint não abre git
  por desenho;
- três regras do motor passam a ler a linha de fatia: `task-requirements-link` lê a coluna
  REQ, `slice-row-exists` dispara por `status` em `ready` ou além, e
  `tasks-parallel-disjoint` lê a dependência só da coluna `Depende de`. `state-pr-reference`
  perde a perna de `tasks.*.pr`;
- o commit da fatia traz `Delivery:`, `Task:` e `Req:` em linhas próprias, e a regra nova
  `slice-commit-evidence` (camada 4 de `metrics/verify.sh`, git local, `portada_aviso`)
  confronta o `status` de cada task com os commits que a nomeiam e o `Req:` com a coluna REQ;
- o `schema_version` fica `"2.0"`.

### Parte 5 — revisor isolado com prompt fixo, e ataque ao plano por risco

A partir do Level 2, a revisão roda **sempre** (o Level 1 fica de fora) num sub-agente novo, com um prompt fixo copiado
palavra por palavra: o pedido literal e o plano, sem resumo do autor. Só é achado o que foi
confirmado por uma sonda descartável; o resto é nota. Há uma única passada de correção e nenhuma
segunda revisão. A lente adversarial antes do Gate 1 passa a disparar por **porta de mão única**
(contrato, schema, dependência nova) ou por **escrita em terceiro**, e não mais pelo nível.

Duas seções entram no bloco de spec do `planning.md`: `Nunca pode acontecer`, em que cada item
tem um mecanismo e um critério cujo teste falha sem ele, e `Comportamento externo`, em que cada
linha diz como foi verificada e uma linha `assumido` bloqueia a aprovação.

### Parte 6 — nenhuma compatibilidade retroativa

A `v3.0.0` passa a ser o **piso**. Removidos: `migrate-artifacts.py`, `checks/migration.sh`,
`fixtures/migration/`, a tabela `LEGADO_PARA_CONSOLIDADO`, a regra `artifacts-legacy-layout`, os
fallbacks de formato antigo do motor, os casos `legado/*` da suíte, o passo de migração do
`sanity-central.sh`, o gancho de migração do `install.sh`, `migrations/` e a prosa de formato
antigo no payload. Os exemplares e as fixtures que sobram são reescritos no formato novo, não
convertidos.

O `schema_version` vigente sobe para `"2.0"`, que passa a ser também o piso: estado com versão
menor é achado de erro, nunca candidato a migração. A subida acontece na **S3**, e não na S1,
porque é a S3 que muda a forma do estado: subir antes obrigaria a subir de novo, e a reescrever
duas vezes os 88 arquivos de fixture que declaram a versão.

Os **dois** modos de instalação ficam: por repositório (`install.sh` com `.ai/framework.lock`) e
global (`install-global.sh` + `init-project.sh`). A proposta inicial removia o modo por
repositório, e foi revertida antes de qualquer código por dois fatos levantados ao mapear a
fatia:

- o modo global é necessário ao fluxo do mantenedor;
- o modo por repositório é a base de tudo o que verifica o framework: o payload cita
  `.ai/<destino>/` 595 vezes em 71 arquivos, `checks/scenario-target.sh` e
  `checks/install-fixture.sh` montam o filho com `install.sh`, os checks 2 e 10 de
  `validate-source.sh` leem a lista de caminhos dele, e só nele a CI de um filho roda o lint
  sem instalar nada antes.

Remover qualquer um dos dois deixou de ser poda e passou a ser reescrita. A duplicação é aceita.

### Parte 7 — custo dos gates

`validate-source.sh` ganha `--only <check>`, e cada caso de `selftest-source.sh` roda **só** o
check que tem como alvo. `mutation.sh` completo continua fatiado na CI.

A medição por check (S2) mostrou que o check 6 leva 46,9 dos 49 s, porque roda a suíte
adversarial inteira; os outros dez somam menos de 1 s. Por isso a S2 também paraleliza a suíte
(`--jobs`, um caso por núcleo, saída na ordem declarada) e tira a execução avulsa dela do
`sanity-central.sh` e da CI, que repetia o check 6.

### O que esta decisão NÃO propõe

- Remover contrato, breaking change, rollback, revisão de risco, mapa de entrega, estratégia de
  vários PRs, dependência entre entregas ou métricas. Esses são o diferencial do framework.
  Continuam existindo como **blocos condicionais**, carregados sob demanda.
- Remover gates humanos ou a aprovação com citação literal.
- Tocar na proposta de governança de contrato entre repositórios, que segue aberta e independente.
- Mudar a tolerância por estado de `DEC-003` (entrega fechada fica na MINOR em que fechou). Ela
  protege entregas **futuras** e não versões passadas.

## Fatias, uma por PR, nesta ordem

| # | Fatia | Partes | Por que nesta posição |
|---|---|---|---|
| S1 | Remover o legado | 6 | encolhe tudo o que as outras fatias editam |
| S2 | Medir e cortar o custo dos gates | 7 | toda fatia seguinte roda os gates várias vezes |
| S3 | Artefatos fixos, estado derivado e `schema_version` `"2.0"`, em quatro commits: S3a schema, S3b fatias, S3c verificação no `review-record`, S3d `intake` no `planning` | 3, 4, 6 | muda schema, motor, templates e exemplares juntos |
| S4 | Revisor isolado e gatilho por risco | 5 | depende do `review-record` da S3 |
| S5 | Núcleo e carregamento sob demanda | 1 | depende de saber quais arquivos sobraram |
| S6 | Poda de prosa e check anti-versão | 2 | por último, sobre o texto final |

Cada fatia fecha com `checks/sanity-central.sh` verde e registra antes/depois nas medições
acima: palavras do carregamento obrigatório, tempo de cada gate e arquivos por exemplar.

## Resultado das fatias

Medido nesta máquina (8 núcleos), em sequência. Os números "depois" da S2 foram tirados com
outra carga rodando na máquina e são, por isso, um teto.

| Fatia | Medida | Antes | Depois |
|---|---|---|---|
| S1 | linhas removidas · adicionadas | — | 2.480 · 105 |
| S1 | regras no catálogo · casos na suíte | 82 · — | 81 · 590 |
| S2 | `validate-source.sh` | 49 s | 21 s |
| S2 | `selftest-artifacts.py` | 46 s | 19 s (`--jobs 1` na mesma carga: 68 s) |
| S2 | `checks/selftest-source.sh` | 241 s | 7 s |
| S2 | `checks/sanity-central.sh --delegated mutation` | ~350 s (soma dos gates) | 62 s |
| S1+S2 | `checks/mutation.sh` completo | ~17 min (declarado) | 1.454 s (24 min, com outra carga na máquina) · 298/305 = 97,7%, 7 vivos |
| S3b | regras no catálogo · casos na suíte | 81 · 590 | 80 · 589 |
| S3b | artefatos fixos em Level 2 (task, um PR) | 3 (`intake`, card, relatório) | 2 (`intake` com `## Fatias`, relatório) |
| S3c | artefatos fixos em Level 2 (task, um PR) | 2 | 1 (`intake` com `## Fatias` e `## Verificação`) |
| S3c | templates | 10 | 9 |
| S3d | arquivos de uma entrega Level 5 completa (uma task, um PR) | 9 | 6 (`delivery-state`, `planning`, `safety`, `approvals`, `review-record`, `closeout`) |
| S3d | seções do template `intake.md` | 18 | 7 |
| S1–S3 | `checks/mutation.sh` completo | 298/305 = 97,7%, 7 vivos | 291/301 = 96,7%, 10 vivos: os 6 anteriores e 4 novos no código de fatias (`celulas_com_escape`, `linhas_de_fatias`, `fatias_em_disco`, `regra_slice_verification`) |
| S3 (fecho) | `checks/mutation.sh` completo | 291/301 = 96,7%, 10 vivos | 296/302 = 98,0%, 6 vivos — os mesmos de antes de S3 |
| S4 | regras no catálogo · casos na suíte (falsificantes + legítimos) | 80 · 595 (406 + 189) | 85 · 643 (439 + 204) |
| S4 | seções da parte de triagem do `review-record` | 11 (`Modo` opcional, 9 categorias, `Recomendação`) | 6 (`Modo`, `Prompt do revisor`, `Achados confirmados`, `Notas`, `Passada de correção`, `Recomendação`) |
| S4 | nível a partir do qual o modo de revisão é obrigatório | 4 | 2 |
| S4 | gatilho da lente de spec | nível ≥ 4 | porta de mão única aberta (4 booleanos), qualquer nível |
| S4 | `checks/mutation.sh` completo | 296/302 = 98,0%, 6 vivos | primeira passada 312/322 = 96,9%, 10 vivos (4 novos, nos ramos de célula e seção vazias de `spec-never-mechanism`, `spec-external-verified` e `ai-review-finding-probed`); depois de quatro casos falsificantes, 316/322 = 98,1%, 6 vivos — os mesmos de antes de S4 (1.874 s) |
| P4 | campos do estado removidos | — | 9: `diff_budget{}` e oito do item de task; o item de task passa de 11 campos para 3 |
| P4 | chaves distintas do esqueleto do estado (check 11) | 95 | 84 |
| P4 | `delivery-state.json` dos exemplares, `exemplar-conforme` · `exemplar-l4-completo` (`wc -c`) | 1.620 · 6.104 bytes | 1.149 · 5.566 bytes |
| P4 | regras no catálogo · casos na suíte do motor (falsificantes + legítimos) | 85 · 643 (439 + 204) | 86 · 639 (435 + 204): saem três casos de `tasks.*.pr` e dois de `requirements` no estado, entra um legítimo de task `pending` sem linha |
| P4 | casos da camada 4 do `verify.sh` (`check-examples.sh`, passo 5) | — | 10 (7 falsificantes + 3 legítimos) |
| P4 | mutação manual da camada 4, que a `checks/mutation.sh` não cobre (só mede o motor) | — | 10/10 mutantes mortos; o único vivo da primeira passada (`len(entregas) != 1`) morreu com dois casos novos |
| P4 | `checks/mutation.sh` completo | 316/322 = 98,1%, 6 vivos | 311/317 = 98,1%, 6 vivos (2.207 s). Cinco mutantes a menos, porque saiu código do motor. Nenhum vivo no código da P4: os seis estão em `protegido` (falha interna), na isenção por estado, na detecção de `gh` e nos ramos de `OSError` e `ValueError` da leitura de diretório e de JSON |
| P4 | gates, em sequência: `validate-source.sh` · `selftest-artifacts.py` · `check-examples.sh` · `install-fixture.sh` · `walking-skeleton.sh` · `selftest-source.sh` · `mutation.sh --selftest` | — | 11 · 10 · 2 · 6 · 1 · 6 · 1 s, todos exit 0 |
| S5 | bloco gerido, `wc -w` do trecho entre os marcadores inclusive: por repositório · global | 484 · 629 | 867 · 1.068 (o check 12 conta sem as linhas de marcador: 861 · 1.062) |
| S5 | carregado em **qualquer** intenção, global (bloco + `delivery-router` + `context-loading-policy` + `level-policy`) | 11.475 (629 + 4.648 + 3.415 + 2.783) | 1.068, só o núcleo (−90,7%) |
| S5 | o mesmo, por repositório | 11.330 | 867 (−92,3%) |
| S5 | "iniciar mudança" em Level 1 e 2 sem gatilho de carga completa, global (+ `context-discovery`, `change-classification`, `artifact-selection`, `quality-model`) | 15.435 (11.475 + 3.960) | 5.068 (1.068 + 4.000) |
| S5 | carga completa (Level 3+, contrato/schema/segurança, gate, intenção não mapeada), global | 11.475 | 11.986: o núcleo mais os três arquivos, que só deixaram de ser reflexo e ganharam 72 palavras de ajuste. O núcleo repete a tabela de níveis, por isso este caso fica 511 palavras mais caro |
| S5 | check 12 do `validate-source.sh` (`selftest-source.sh`, passo 4d) | — | 7 casos: 6 falsificantes (teto 1.501 por repositório, teto 1.501 global, tabela divergente, ponteiro inexistente, paridade entre modos, seção ausente) + 1 legítimo (exatamente 1.500); a árvore real também passa |
| S5 | mutação manual do check 12, que a `checks/mutation.sh` não cobre | — | 7/7 mortos (`>` → `>=`, `>` → `> teto + 1`, sem confronto de tabela, sem `isfile`, paridade frouxa, seção ausente ignorada, contagem por linha) |
| S5 | instalação global de ponta a ponta (`install-global.sh` + `init-project.sh` num `HOME` temporário, tag local `v9.9.9`) | — | `CLAUDE.md` e `AGENTS.md` com 1.062 palavras, raiz absoluta, nenhum token restante e os 25 ponteiros resolvidos |
| S5 | gates, em sequência: `validate-source.sh` · `selftest-artifacts.py` · `check-examples.sh` · `install-fixture.sh` · `walking-skeleton.sh` · `selftest-source.sh` · `mutation.sh --selftest` | — | 12 · 10 · 2 · 6 · 1 · 8 · 1 s, todos exit 0 |
| S6 | linhas com `vX.Y.Z` em `framework/agent/` e `framework/skills/` | 30 (todas em `agent/`) | 0 |
| S6 | ênfase em caixa alta (`NÃO`, `NUNCA`, `SEMPRE`, `OBRIGATÓRIO`, `OBRIGATÓRIA`) em `agent/` e `skills/` | 44 | 11: 5 na linguagem dos guards da `state-machine.md`, 4 literais de seção ou de formato (`O que este PR NÃO garante`, `NÃO FAÇA`, `(OBRIGATÓRIA)`) e 2 na regra de que o agente nunca roda o instalador |
| S6 | linhas com "nesta versão" ou "desta versão" · com "linhagem" ou "na origem" · com caminho `docs/decisions/DEC-*` | 56 · 11 · 10 | 0 · 0 · 0 |
| S6 | palavras de `framework/agent/` · `framework/skills/` | 24.804 · 22.105 | 23.000 · 22.038 (−7,3% em `agent/`) |
| S6 | carga completa, global (núcleo + `delivery-router` + `context-loading-policy` + `level-policy`) | 11.986 | 11.489 (1.068 + 4.379 + 3.334 + 2.708) |
| S6 | check 13 do `validate-source.sh` (`selftest-source.sh`, passo 4e) | — | 5 asserções: 3 falsificantes (versão em `agent/`, a versão nomeada, versão em `skills/`) + 2 legítimas (versão em `templates/`, número sem prefixo `v`) |
| S6 | mutação manual do check 13 | — | 7/7 mortos (alvo só `agent/`, só `skills/`, alvo com `templates/`, sem fronteira esquerda, `v` opcional, um dígito só, achado descartado) |
| S6 | gates, em sequência: `validate-source.sh` · `selftest-artifacts.py` · `check-examples.sh` · `install-fixture.sh` · `walking-skeleton.sh` · `selftest-source.sh` · `mutation.sh --selftest` | — | 11 · 10 · 2 · 6 · 1 · 9 · 1 s, todos exit 0 |

## Opções consideradas

| Opção | Rejeitada porque |
|---|---|
| Manter o payload e só podar prosa | ataca palavras, mas mantém o crescimento por task e o legado, que são os custos que se multiplicam |
| Adotar o `tlc-spec-lean` no lugar do framework | ele não cobre contrato, breaking cruzado, rollback, vários PRs nem métricas |
| Manter a leitura de formato antigo "por precaução" | não existe adoção a proteger; é motor, suíte, fixture e prosa mantidos para ninguém |
| Fazer tudo num PR só | diff grande demais para revisar e impossível de reverter por parte |

## Consequências

Positivas:
- O Level 1 deixa de pagar ~15 mil palavras de contexto.
- O número de arquivos de uma entrega deixa de depender do número de tasks.
- Some uma classe inteira de manutenção: migrador, fixture de migração, casos legados e
  fallbacks no motor.
- A suíte de fonte deixa de rodar 11 checks para testar 1.

Negativas aceitas:
- `v3.0.0` não lê entregas da `v2.x`. Aceito porque não há nenhuma em uso.
- Menos arquivos significa um `planning.md` maior por entrega, o mesmo custo que `DEC-010`
  declarou e conteve com carregamento por etapa.
- O revisor isolado a partir do Level 2 gasta um sub-agente por entrega pequena.
- O núcleo de 1.500 palavras pode deixar de fora alguma regra que hoje o agente lê sempre. Isso
  só aparece nos cenários de harness, e por isso o critério de matar abaixo existe.

## Como a decisão seria verificada

- Teto de palavras do núcleo: check novo em `validate-source.sh`.
- Nenhuma citação de versão em `framework/agent/` e `framework/skills/`: check novo.
- Nenhum resíduo do legado: `grep` de `legado`, `LEGADO_PARA_CONSOLIDADO` e
  `artifacts-legacy-layout` vazio no payload e no motor.
- Arquivos por nível: os exemplares de L2, L3 e L4 têm exatamente os arquivos da tabela da
  parte 3, conferidos por `check-examples.sh`.
- Comportamento: os cenários de `harness/` e `checks/anti-ceremony.sh` verdes depois da S5.

## Critério de matar

Se, depois da S5, algum cenário de `harness/` que hoje passa passar a falhar por regra que o
núcleo deixou de carregar, a parte 1 é revertida e o núcleo volta a incluir os arquivos
completos. As outras partes continuam.

## Aprovação

- Quem: xguerreiro
- Quando: 2026-12-30T19:48:12Z
- Citação literal: `Aprovo, siga`

Aprovadas junto as três recomendações apresentadas com a proposta: manter só um modo de
instalação, `schema_version` `"2.0"` como piso sem tolerância para versões anteriores, e revisor
isolado a partir do Level 2 com o Level 1 de fora.

As quatro decisões de forma da S3 (tabela `## Fatias` no `planning.md`, `intake.md` enxuto como
artefato único do Level 2, `closeout.md` mantido, verificação como seção do `review-record`)
foram escolhidas pelo mantenedor em 2026-12-30, nas opções recomendadas.

A quarta (verificação no `review-record`) foi revista na S3c, antes do commit. O guard
`IMPLEMENTING_TASK -> VERIFYING_TASK` exige a verificação antes do PR, e um `review-record` com
só a seção de verificação dava 13 erros de lint (as partes do PR ainda não existem). A seção foi
para o `planning.md` (e o `intake.md` no Level 2), junto da tabela de fatias, e nenhuma regra foi
afrouxada. Escolha do mantenedor em 2026-12-30, na opção recomendada.

As quatro decisões de forma da S4 foram escolhidas pelo mantenedor em 2026-12-30, nas opções
recomendadas, em dois registros:

- no diálogo de múltipla escolha da sessão principal, as opções `Aviso (Recommended)`,
  `Viram o prompt fixo (Recommended)`, `Quatro booleanos (Recommended)` e
  `Fora do teto (Recommended)`;
- na sessão que implementou a S4, a mensagem literal `Aprovo as quatro`.

1. `self_reviewed` continua como modo degradado com aviso; o modo passa a ser obrigatório a
   partir do Level 2 (`NIVEL_AI_REVIEW` 4 → 2).
2. As nove seções de categoria saem do `review-record` e viram a lista de busca do prompt
   fixo. Regras novas: `ai-review-fixed-prompt` e `ai-review-finding-probed`. O texto do
   prompt mora em `framework/skills/ai-review.md` e numa constante do motor, que o check 1
   confronta.
3. A lente de spec dispara por `has_contract_change`, `has_schema_change`,
   `has_new_dependency` ou `writes_third_party`, em qualquer nível, e só o booleano `false`
   fecha a porta. `spec_review_done` saiu de `l4-planning-artifacts`.
4. `Nunca pode acontecer` e `Comportamento externo` ficam fora do teto de 40 linhas. Regras
   novas: `spec-never-mechanism`, `spec-external-verified` e `spec-external-assumed`.

As três decisões de forma da Parte 4 foram escolhidas pelo mantenedor em 2026-12-30, nas
opções recomendadas, no diálogo de múltipla escolha da sessão que implementou a parte:
`Duplicatas das fatias (Recommended)`, `Regra no verify.sh, aviso (Recommended)` e
`Fica "2.0" (Recommended)`.

1. Saem do estado os nove campos que repetem a linha de fatia, a seção de verificação ou
   `prs.*.tasks`; `tasks.*.status`, `contains_breaking_change` e `task_issue` ficam. O corte
   literal, que tirava também `artifacts{}` e `current_stage`, foi a alternativa recusada.
2. O formato do commit vira regra, `slice-commit-evidence`, na camada 4 de
   `metrics/verify.sh`, em aviso. As alternativas eram erro e convenção sem executor.
3. O `schema_version` fica `"2.0"`: ele nasceu na S3a e nunca foi publicado (a `LATEST` é
   a `v2.0.0`, com `"1.0"`).

Limite encontrado na P4 e declarado em `limite_declarado_commit_evidence`: a camada 4 lê o
histórico do repositório filho, e rebase ou squash que descarta as mensagens apagam a
evidência. Por isso a regra é aviso e `--severity erro` não a promove.

Limite encontrado na S4 e declarado em `limite_declarado_prompt_fixo`: um resumo do autor
escrito **dentro** da vaga do pedido literal passa no lint, porque a vaga aceita qualquer
texto. A regra afere o prompt registrado, não o enviado.

As quatro decisões de forma da S5 foram escolhidas pelo mantenedor em 2026-12-30, nas opções
recomendadas, no diálogo de múltipla escolha da sessão que implementou a fatia:
`Cópia confrontada (Recommended)`, `L3+, gate, fallback (Recommended)`,
`Remover do núcleo (Recommended)` e `Só deixam de ser reflexo (Recommended)`.

1. `level-policy.md` continua dono da tabela de níveis e do orçamento de diff. O núcleo leva
   uma cópia, e o check 12 reprova quando as linhas divergem. A alternativa recusada fazia do
   núcleo a fonte e obrigava a reescrever as referências de "fonte única" das skills.
2. Os três arquivos completos entram quando o nível é 3 ou mais; quando há contrato, schema,
   segurança, dado sensível ou operação crítica, em qualquer nível; quando a etapa abre ou
   responde gate; e quando a intenção não está mapeada. A alternativa recusada era o texto
   literal da parte 1 (só Level 3+ ou gate).
3. Sai do núcleo por repositório o parágrafo que mandava não planejar nem implementar a
   partir do Level 3. Ele contradizia a seção "Nível acima do instalado" do roteador, que
   diz que esta versão não tem parada por nível, e pela hierarquia o `AGENTS.md` vencia o
   roteador. O stub global já não tinha esse parágrafo.
4. Os três arquivos não encolhem na S5. Mudaram só a seção "Sempre carregar" da
   `context-loading-policy.md`, a nota de dona da tabela no `level-policy.md` e o `loads:`
   das skills que os carregavam em Level 1 e 2 (`delivery-router`, `change-classification`,
   `context-discovery`, `artifact-selection`, `scoped-implementation` e `task-slicing`). A
   poda é da S6.

Forma do check, sem pergunta: check 12 do `validate-source.sh`, `len(texto.split())` (a
contagem do `wc -w`) entre os marcadores dos dois stubs, teto em `NUCLEO_TETO_PALAVRAS`.

Limite da S5: o critério de matar depende dos cenários de `harness/` e de
`checks/anti-ceremony.sh`. Os dois exigem uma sessão de agente limpa por cenário e **não
foram executados** nesta fatia. A parte 1 fica sem essa verificação de comportamento até
alguém rodá-los.

As três decisões de forma da S6 foram escolhidas pelo mantenedor em 2026-12-30, nas opções
recomendadas, no diálogo de múltipla escolha da sessão que implementou a fatia:
`Cirúrgica (Recommended)`, `Apagar o já registrado (Recommended)` e
`vX.Y.Z em agent/ e skills/ (Recommended)`.

1. A poda é cirúrgica: saem citação de versão, parágrafos e seções de histórico ("o que a
   vX mudou", "linhagem de origem", "nesta versão", ponteiros para `docs/decisions/`) e a
   caixa alta onde não há risco real. O negrito só caiu nos trechos editados. A alternativa
   recusada era a forma literal da parte 2, com imperativo em todo o texto e negrito em uma
   regra por seção (1.842 trechos em negrito em 296 seções). **A parte 2 fica, por isso,
   cumprida pela metade no negrito**, por escolha do mantenedor.
2. Histórico que já estava no `CHANGELOG.md` ou numa `DEC-*` foi apagado. O único trecho sem
   registro (o custo de 54 linhas da etapa de spec antes da consolidação) foi para o
   `EVOLUTION.md`, seção "Histórico retirado do payload".
3. O check 13 reprova `vX.Y.Z` em `framework/agent/` e `framework/skills/`, sem lista de
   exceção. O exemplo de gatilho com número de versão no roteador foi reescrito sem ele.

A poda achou seis frases de regra que contradiziam o framework vigente, e elas foram
corrigidas junto: `quality-model.md` e `operating-modes.md` diziam que o Gate 4 não tem
mecanismo; as skills `delivery-router`, `context-discovery`, `spec-planning` e
`scoped-implementation` mandavam parar ou não implementar a partir do Level 3, ou diziam
que os blocos de Level 4 e 5 não existem. A skill `delivery-router` também falava em "três
rotas", e são dez.

A primeira foi revertida depois, antes de qualquer código (ver `## Decisão proposta`, parte 6):

- Quando: 2026-12-30
- Citação literal: `Nao posso deixar de ter a global, será necessário para meu fluxo.`
