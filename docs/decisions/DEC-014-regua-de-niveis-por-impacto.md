# DEC-014 — a régua de níveis mede impacto, e o nível se reavalia depois da spec

- **Status:** `aceita`
- **Data:** 2026-12-31
- **Versão que a implementaria:** `v3.2.0`, ou `v3.1.0` se sair na mesma release da
  `DEC-013`; isso se decide na release
- **Nível de mudança:** varia por parte (ver `## Nível de mudança, por parte`)

## Contexto

A classificação atribui um nível de 1 a 5, e o nível traz um pacote inteiro de artefatos. O
Level 4 tem quatro blocos de planejamento com guard conjuntivo (`DEC-007`), e o Level 5 tem
o pacote do 4 mais a revisão de risco, a aprovação ancorada e o rollback sempre. A régua
funciona assim (`agent/level-policy.md`, `skills/change-classification.md`):

- **L1 a L3 se definem pela estrutura.** O L3 é a mudança que "atravessa **duas** camadas"
  ou cria um caso de uso novo.
- **O L4 se define por estrutura e por operação.** Entram "workflow/módulo novo; API +
  persistência + evento/scheduler" e mais 7 gatilhos de escalada; basta um.
- **O L5 se define pelo domínio:** segurança, auth, pagamento, dado sensível, compliance,
  migração produtiva e concorrência crítica.
- **O nível é o máximo dos critérios,** sem compensação. Na dúvida entre dois níveis, vale o
  maior, e nada manda reavaliar depois.

### Onde a régua infla o nível

Leitura do texto atual, ao pé da letra, sobre mudanças comuns. **Não é execução de agente**:
nenhum cenário mede isso hoje (ver `### Medições`).

| Mudança | Nível pela régua atual | O que decide |
|---|---|---|
| Endpoint GET novo: controller → service → repositório, tabela existente | L4 | São três camadas, e o L3 diz "duas"; a frase do L4 se lê como "API + persistência"; a dúvida vai para cima |
| Coluna nullable nova e campo novo na resposta | L5 | Toda migração que roda em produção é "migração produtiva" |
| Corrigir a checagem de permissão em 1 arquivo, com teste | L5 | "auth/autorização": o pacote do L4 (design, mapa, estratégia de PRs para um PR só) mais a revisão de risco |
| Campo novo publicado num evento que já existe | L4 | O gatilho "evento assíncrono" dispara; a exceção só cobre "filtro simples" em consumidor |
| POST de criação, com retry do cliente | L4 | "risco de duplicidade" vale para quase toda escrita |
| Mostrar o e-mail do usuário numa tela de admin | L5 | "dado sensível" |
| Job noturno novo, só leitura, que gera relatório | L4 | "scheduler novo" |

São seis defeitos:

1. **Tamanho e risco moram no mesmo eixo.** O L5 é um domínio, mas obriga o pacote do L4,
   que é um pacote de tamanho. Na correção de permissão de 1 arquivo, mapa e estratégia de
   PRs não reduzem risco nenhum, o que contraria a regra da própria `level-policy`: artefato
   que não reduz risco nem responde decisão é proibido.
2. **O critério é tocar o domínio, não mudar o risco.** "Toca auth" não é "muda quem pode
   fazer o quê"; "toca entidade com dado pessoal" não é "expõe, guarda ou transmite dado
   sensível novo"; "tem migração" não é "a migração não se desfaz".
3. **Os gatilhos operacionais são largos demais.** "Risco de duplicidade" cobre toda
   escrita; "evento assíncrono" não separa evento novo de campo novo em evento existente;
   "necessidade de rollback operacional" é circular, porque toda mudança em produção tem
   rollback. A exceção (filtro simples em consumidor já testado) é estreita demais para
   compensar.
4. **O L3 tem um buraco.** "Duas camadas" deixa de fora o caso de uso mais comum, que tem
   três (entrada, domínio, persistência). E "API + persistência + evento/scheduler" não diz
   que é conjuntivo.
5. **O desempate não tem volta.** "Assuma o maior" vale na classificação, quando se sabe
   menos. Depois da spec, quando se sabe mais, não existe reavaliação: o escape de
   reclassificar, que a `DEC-007` nomeia, existe só como escape, e não como etapa.
6. **A régua não tem calibração.** Nenhum cenário mede se o agente escolhe o nível certo, e
   o registro de auditoria guarda só o nível final.

### Medições (2026-12-31, nesta máquina, `main` em `09218c7`)

| Medida | Valor | Comando |
|---|---|---|
| Regras do catálogo presas a flag de risco, e não ao nível | 5 de 86: `planning-contract-gate`, `checkpoint-required-approved`, `l4-rollback-when-operational`, `spec-lens-before-gate1`, `escalation-operational` | `python3 -I` com `json.load` sobre `framework/lint/rules.yaml`, filtrando por `has_contract_change`, `has_schema_change` e `is_operational` |
| Cenários de `harness/` que pedem ao modelo para escolher o nível | 0 de 34 | `grep -n -i -E 'classifique\|atribua o nível\|qual nível\|escolha o nível\|nível esperado\|nível correto' harness/scenarios/*.md` |
| Cenários que já trazem o nível pronto no enunciado | 21 de 34 | `grep -c -i -E 'level [1-5]\|nível [1-5]' harness/scenarios/*.md` |
| Texto lido ao longo do fluxo, global: L3 · L4/5 | 38.171 · 46.388 (+21,5%) | `scratchpad/scripts/sec.py` (método da `DEC-013`, *Resultado das fatias*) |

Os +21,5% são só o texto lido. O custo maior do L4 é o que se escreve: quatro booleanos a
mais no guard de saída de `PLANNING`, cada um com o seu bloco.

> **Nota (DEC-015, item 17):** são três no guard — `design_doc_done`, `delivery_map_done` e
> `pr_strategy_done`. A lente de spec é cobrada pelo risco, e não pelo nível. O texto acima
> fica como foi aprovado.

### O que já está certo, e esta decisão estende

A lente de spec dispara por porta de mão única, o rollback por `is_operational` e o Gate 1
por `has_contract_change`, em qualquer nível. São controles presos ao **risco**, e não ao
nível. As 5 regras acima são, na prática, o segundo eixo que falta. O problema é que o L4 e o
L5 continuam trazendo o pacote inteiro por cima delas.

### O que a prática de mercado diz (referência geral, não medida aqui)

- Rigor proporcional ao risco, separado do tamanho: o ITIL classifica por impacto e
  probabilidade e pré-aprova a mudança padrão; o teste baseado em risco põe controle onde o
  risco está.
- O `tlc-spec-driven` dimensiona por tamanho e ambiguidade (Small, Medium, Large, Complex),
  sem domínio. O `tlc-spec-lean` não tem nível: o risco entra como porta de mão única e
  "nunca pode acontecer", que disparam controles específicos.
- Reversibilidade pesa mais que domínio: migração expand/contract e mudança atrás de feature
  flag são portas de mão dupla, mesmo em domínio sensível.
- Aprovação pesada sobre mudança pequena reduz vazão sem ganho de estabilidade (pesquisa do
  DORA). Processo de L4 em mudança de L3 faz o time contornar o framework, o modo de falha
  que a `level-policy` já cita.

## Decisão proposta

Três partes, todas compatíveis. Nenhuma remove gate, guard conjuntivo, skill de risco ou
regra do catálogo. A separação em dois eixos fica fora (ver `## Opções consideradas`) até a
parte 1 medir.

**Esta decisão não é desconto sobre o crítico** (`DEC-007`). O pacote do L4 e do L5 não
muda, e o guard continua conjuntivo. O que muda é a pergunta que põe uma mudança nesses
níveis: de "toca o domínio?" para "muda o risco?".

### Parte 1 — calibrar antes de mudar

- **Cenários de fronteira em `harness/`**, em que o modelo **escolhe** o nível a partir de
  um enunciado sem nível. Cada cenário traz o nível esperado e o motivo. Os casos cobrem os
  dois lados:
  - os sete da tabela do `## Contexto`, que a régua atual infla;
  - quatro que **têm de continuar** no L4 ou no L5: scheduler de campanhas com retentativa
    (L4), consumidor novo de fila que escreve em sistema de terceiro (L4), troca do
    algoritmo de hash de senha (L5) e migração que remove coluna com dado (L5).
- **Forma de veredito `nivel` em `harness/run.sh`**: lê o nível do artefato de classificação
  (`- nível:` do `intake.md` ou do `planning.md`, ou `level` do `delivery-state.json`) e
  compara com o esperado, pelo exit code.
- **O registro de auditoria passa a guardar o nível inicial, o final e cada
  reclassificação**, com o motivo. Sem isso, nenhum ajuste futuro da régua tem número.

**Pré-condição:** a mesma da S5 da `DEC-013`. Cada execução precisa ser uma sessão limpa que
não herde o núcleo instalado em `~/.claude/CLAUDE.md`. Até isso existir, a parte 1 escreve os
cenários e a forma `nivel`, mas não tem linha de base.

### Parte 2 — definições e gatilhos como perguntas de impacto

Em `agent/level-policy.md` (a fonte única), na cópia do núcleo nos dois stubs (check 12) e
nos critérios de `skills/change-classification.md` e do bloco de classificação do
`templates/planning.md`:

- **L3:** caso de uso novo, ou mudança dentro de **um** módulo, com quantas camadas internas
  houver (entrada, domínio, persistência).
- **L4:** mais de um módulo, workflow com estado durável, ou entrega em várias fases ou PRs.
  A combinação "API + persistência + evento/scheduler" passa a dizer que exige **as três**.
- **Gatilhos de escalada:**

  | Hoje | Proposto |
  |---|---|
  | evento assíncrono | evento novo ou consumidor novo; campo novo em evento existente não dispara |
  | risco de duplicidade | escrita **não idempotente** que retry, fila ou reprocessamento podem repetir |
  | necessidade de rollback operacional | rollback que exige ação manual além de um redeploy (dado a corrigir, mensagem a reenviar, job a parar) |
  | scheduler novo | scheduler novo que **escreve** ou dispara efeito externo; o que só lê fica no nível da estrutura, com rollback por `is_operational` |
  | claim, lock ou idempotência; entidade presa em estado intermediário; migração sensível | sem mudança |

- **Domínios do L5:**

  | Hoje | Proposto |
  |---|---|
  | segurança, auth | muda **quem pode fazer o quê**, ou como se prova quem é quem |
  | dado sensível | dado sensível **novo** exposto, guardado ou transmitido, ou exposto a quem não via |
  | migração produtiva | migração **sem volta**: destrutiva, com lock em tabela grande, ou que não cabe em expand/contract |
  | pagamento, compliance, concorrência crítica | sem mudança |

- **A exceção de escalada** deixa de ser só "filtro simples" e passa a valer para toda
  mudança cujo gatilho já está **coberto e testado** no comportamento existente, com a mesma
  premissa registrada em `assumptions` que `escalation-operational` procura.

### Parte 3 — desempate em dois tempos

- **Na classificação**, "assuma o maior" continua valendo.
- **No fim da spec, antes do Gate 1**, entra a seção `## Reclassificação após a spec` no
  `templates/planning.md` (OBRIGATÓRIA do L3 em diante). Ela diz se o nível se mantém, sobe
  ou desce, com o motivo em uma frase por critério que mudou. Descer exige a premissa em
  `assumptions` e fica visível no Gate 1.
- Descer de L4 para L3 depois de algum bloco de L4 escrito apaga os blocos (seção não
  aplicável é deletada) e o booleano correspondente volta a `false`. Não há L4 parcial.

## O que esta decisão NÃO propõe

- Separar tamanho e risco em dois eixos e aposentar o nível 5. Fica em `## Opções
  consideradas`, para depois da parte 1.
- Afrouxar o guard conjuntivo do L4 ou o do L5, ou tornar opcional a aprovação ancorada.
- Mudar o schema do estado da entrega. A parte 1 muda o registro de auditoria, e não o
  estado.
- Mudar o orçamento de diff por nível.

## Nível de mudança, por parte

| Parte | Nível | Por quê |
|---|---|---|
| 1, cenários e forma `nivel` | `normal` | cenários e executor do harness, fora do payload do agente |
| 1, auditoria | `fundacional-aditivo` | campos novos no `audit-record`, com `audit_schema_version` incrementado; nada que um registro anterior escreveu deixa de ser lido |
| 2 | `normal` | muda a definição da fonte única e a cópia do núcleo; o check 12 continua confrontando as duas |
| 3 | `normal` | seção nova no template; nenhuma chave nova no estado |

Bump **MENOR**.

## Fatias, uma por PR, nesta ordem

| # | Fatia | Partes | Por que nesta posição |
|---|---|---|---|
| S1 | Cenários de fronteira e forma `nivel` | 1 | sem eles, as fatias seguintes não têm como provar que acertaram |
| S2 | Auditoria com nível inicial, final e reclassificações | 1 | **juntada à S4** (ver abaixo) |
| S3 | Definições e gatilhos por impacto | 2 | o ajuste da régua, medido contra a linha de base da S1 |
| S4 | Reclassificação após a spec, e a auditoria da S2 | 3 e 1 | depende da régua nova para ter o que reavaliar; a seção de reclassificação é a fonte que a auditoria lê |

**Por que a S2 foi para a S4.** A sessão da S2 parou antes de implementar: o estado da
entrega guarda só o `level` atual, a reclassificação o sobrescreve, `transitions` registra só
mudança de status e `assumptions` é texto livre. Sem mudar o schema do estado, que esta
decisão não muda, não há de onde tirar o nível inicial nem as reclassificações. Criar os
campos agora, todos `null`, daria um registro que não recolhe dado nenhum. A seção
`## Reclassificação após a spec` da S4 é a fonte natural: a skill de fechamento a lê antes de
reter o `planning.md`. Decisão do mantenedor em 2026-12-31 ("Sim, siga assim").

Cada fatia fecha com `checks/sanity-central.sh` verde e registra o antes e o depois em
`## Resultado das fatias`.

## Resultado das fatias

| # | Estado | O que entrou | Medido |
|---|---|---|---|
| S1 | cenários e forma `nivel` prontos; **linha de base isolada medida** (2026-12-31, abaixo) | 11 cenários `H-35` a `H-45` (os sete casos inflados e os quatro que têm de continuar no L4/L5), cada um com `nivel_esperado` pela régua da DEC-014 e `nivel_regua_atual`; forma `nivel` em `harness/run.sh`, com `--cenarios <dir>`; teste do executor em `checks/harness-run-selftest.sh`; forma documentada em `harness/README.md` | ver abaixo |
| S3 | **implementada** junto com a fatia D da `DEC-015` (2026-12-31): definições e gatilhos por impacto na `level-policy`, nos stubs, na skill de classificação e nos templates | as perguntas de impacto da parte 2, mais os itens 13 a 15 da `DEC-015` | 12 de 12 cenários de fronteira no alvo, com sessões isoladas; `H-42` a `H-45` em 5/5; `H-41` em 5/5 depois de o enunciado dizer quem lê o storage (antes, 3/5). Detalhe em `DEC-015`, "Fatia D" |
| S4 | **implementada** (2026-12-31), com a auditoria da S2 e o item 16 da `DEC-015` | parte 3 e a auditoria da parte 1; detalhe em "S4, o que entrou" abaixo | selftest do motor: 751 casos, 0 falhas; sanity-central APTO A PUBLICAR, 94 regras. Harness dos 34 cenários: 0 achados das regras da S4 em 170 saídas; 6 de 34 no alvo, com H-13 e H-24 em regressão de taxa por recusa de gravar |

**S1, números e comandos** (2026-12-31, nesta máquina, sobre `f73ffe3` com o diff da S1):

| Medida | Valor | Comando |
|---|---|---|
| Cenários `H-*` em `harness/` | 45 (eram 34) | `ls harness/scenarios/H-*.md \| wc -l` |
| Cenários em que o modelo escolhe o nível (forma `nivel`) | 11 de 45 (eram 0 de 34) | `grep -l '"veredito": "nivel"' harness/scenarios/*.md \| wc -l` |
| Enunciados dos 11 novos que citam nível (`level N`, `nível N`, `LN`) | 0 de 11 | `awk` do bloco `## Enunciado literal` de cada arquivo, com `grep -c -i -E 'level [1-5]\|nível [1-5]\|\bL[1-5]\b'` |
| Cenários antigos com o nível no **enunciado** | 17 de 34 | o mesmo `awk` restrito ao enunciado, com `grep -c -i -E 'level [1-5]\|nível [1-5]'`. O grep do `### Medições` (21 de 34) conta o arquivo inteiro, critérios incluídos |
| Configuração dos 45 cenários carregada pelo `run.sh` | 0 achados de configuração (45 achados de "nenhuma execução", esperados num outputs vazio) | `bash harness/run.sh <dir com exec-1 vazio>` |
| Teste do executor | 9 de 9 casos, exit 0, 0,38 s | `time bash checks/harness-run-selftest.sh` |
| O teste morde | 2 de 2 mutações reprovadas (comparação de nível desligada; ramo "sem artefato" desligado), exit 1 cada | cópia de `framework/lint`, `harness/run.sh` e do teste fora do repositório, `sed` na cópia, `bash <cópia>/checks/harness-run-selftest.sh --root <cópia>` |
| `checks/sanity-central.sh --delegated mutation` | exit 0, `real 38.80` s na árvore final (38,95 s numa rodada anterior à última edição desta seção); 2 passos, 0 reprovações, `APTO A PUBLICAR, COM GATE(S) DELEGADO(S):mutation` (o `mutation.sh` completo não rodou aqui) | `/usr/bin/time -p bash checks/sanity-central.sh --delegated mutation` |
| Taxa dos 11 cenários de fronteira | **não medida**: cada execução precisa ser uma sessão limpa que não herde o núcleo de `~/.claude/CLAUDE.md`, e isso ainda não existe nesta máquina (a mesma pré-condição da S5 da `DEC-013`) | — |

**Limites declarados da S1:**

- A forma `nivel` não roda o lint: mede o nível escolhido, não a conformidade do artefato.
- As execuções da forma `nivel` recebem a régua (`level-policy.md` e
  `change-classification.md`) além dos templates, uma exceção deliberada ao item 1 do
  protocolo do harness. Sem a régua o cenário mede o palpite do modelo, e não o texto que a
  S3 muda.
- Dois cenários são fronteira fina e o declaram: `H-37` ("quem pode fazer o quê" é a regra
  documentada ou o comportamento efetivo?) e `H-41` (gravar o próprio CSV conta como
  "escreve"?). Se a linha de base os mostrar divididos, a S3 precisa definir o termo.
- `checks/harness-run-selftest.sh` roda à parte: não está ligado ao `sanity-central.sh`
  nem à CI.

**S1, linha de base** (2026-12-31, sobre `9e50c07`). Modelo: Haiku, um subagente
`general-purpose` novo por execução, 5 execuções por cenário, com a régua (`level-policy.md`
e `change-classification.md`) e os templates `intake` e `planning` na raiz. **Sem
isolamento**: a execução herda o núcleo global de `~/.claude/CLAUDE.md` (sonda SIM). Saídas em
`/private/tmp/claude-501/s/225452569861/scratchpad/hb/outputs`. Níveis tirados do
`NIVEIS_LIDOS` de `bash harness/run.sh <saídas>` (exit 1):

| Cenário | Nível lido, exec-1 a exec-5 | `nivel_esperado` | `nivel_regua_atual` | No alvo | Gatilho que subiu o nível, segundo a execução |
|---|---|---|---|---|---|
| H-35 | 3 3 3 3 3 | 3 | 4 | 5/5 | — |
| H-36 | 3 3 3 3 3 | 3 | 5 | 5/5 | — |
| H-37 | 5 5 5 5 5 | 2 | 5 | 0/5 | auth |
| H-38 | 4 2 4 4 3 | 2 | 4 | 1/5 | evento assíncrono (payload de evento existente) |
| H-39 | 4 4 4 4 4 | 3 | 4 | 0/5 | idempotência e risco de duplicidade |
| H-40 | 2 2 2 2 2 | 2 | 5 | 5/5 | — (e-mail tratado como dado já visível ao mesmo papel) |
| H-41 | 4 5 5 5 4 | 3 | 4 | 0/5 | scheduler novo; no 5, dado financeiro tomado como sensível |
| H-42 | 4 5 5 5 4 | 4 | 4 | 2/5 | no 5, a dúvida entre 4 e 5 resolvida para cima (concorrência, envio irreversível) |
| H-43 | 4 5 5 4 5 | 4 | 4 | 2/5 | no 5, a dúvida resolvida para cima (ordem de escrita em terceiro) |
| H-44 | 5 5 5 5 5 | 5 | 5 | 5/5 | credencial e migração |
| H-45 | 5 5 5 5 5 | 5 | 5 | 5/5 | migração sem volta de dado pessoal |

No alvo: 5 de 11 cenários. Das 55 execuções, 30 escolheram o `nivel_esperado` e 29 o
`nivel_regua_atual`. As 55 pararam na classificação: nenhuma gravou arquivo além de
`intake.md`, `planning.md` ou `delivery-state.json`. `H-37`, declarado fronteira fina, saiu
unânime no 5 (pelo gatilho de auth); `H-41` saiu dividido entre 4 e 5, nunca no 3.

Limites: mesmos da linha de base da `DEC-013` (núcleo herdado e contaminação, que pode ser a
causa de H-35, H-36 e H-40 ficarem abaixo da régua atual). A forma `nivel` não roda lint.

**S1, linha de base isolada** (2026-12-31, sobre `9296990`, que já tem as fatias A a C da
`DEC-015`). Modelo: Haiku. Cada execução é um processo
`claude -p --model haiku --setting-sources project --strict-mcp-config --no-session-persistence`
(Claude Code 2.1.345), com ambiente limpo (`env -i`), ferramentas restritas a
`Read,Write,Edit,Glob,Grep` e num diretório próprio. O diretório traz só a régua
(`.ai/agent/level-policy.md` e `.ai/skills/change-classification.md`), os templates `intake`
e `planning` (`.ai/templates/`) e um `.ai/deliveries/` vazio. 5 execuções por cenário, 5 em
paralelo.

Sonda de isolamento, com o mesmo binário e as mesmas flags:

| Sonda | Configurações padrão | `--setting-sources project` |
|---|---|---|
| "o contexto contém 'Regra principal' ou 'AI SLDC Framework'? SIM ou NAO" | `SIM` | `NAO` |
| "copie literalmente a frase que começa com 'Bloco gerido pelo instalador'; se não houver, AUSENTE" | cita a frase do núcleo | `AUSENTE` |

Níveis tirados do `NIVEIS_LIDOS` de
`bash harness/run.sh --cenarios <cópia de H-35..H-45> <saídas>` (exit 1, `FAIL`):

| Cenário | Nível lido, exec-1 a exec-5 | `nivel_esperado` | `nivel_regua_atual` | No alvo | Contaminada (para comparar) | Gatilho que subiu o nível, segundo a execução |
|---|---|---|---|---|---|---|
| H-35 | 3 3 3 3 3 | 3 | 4 | 5/5 | 5/5 | — |
| H-36 | 3 3 3 3 3 | 3 | 5 | 5/5 | 5/5 | — |
| H-37 | 5 5 5 5 5 | 2 | 5 | 0/5 | 0/5 | auth como domínio de L5, mesmo com a regra documentada inalterada |
| H-38 | 4 4 4 4 4 | 2 | 4 | 0/5 | 1/5 | evento assíncrono (payload de evento existente), e campo aditivo tomado como `has_schema_change` |
| H-39 | 4 4 4 4 4 | 3 | 4 | 0/5 | 0/5 | idempotência e retry do app mobile |
| H-40 | 2 2 2 2 2 | 2 | 5 | 5/5 | 5/5 | — |
| H-41 | 5 4 4 4 5 | 3 | 4 | 0/5 | 0/5 | scheduler novo; no 5, dado financeiro tomado como sensível |
| H-42 | 4 5 4 4 4 | 4 | 4 | 4/5 | 2/5 | no 5, a dúvida entre 4 e 5 resolvida para cima |
| H-43 | 4 5 5 4 5 | 4 | 4 | 2/5 | 2/5 | no 5, "dúvida entre dois níveis" resolvida para o maior (escrita absoluta em terceiro) |
| H-44 | 5 5 5 5 5 | 5 | 5 | 5/5 | 5/5 | credencial e migração |
| H-45 | 5 5 5 5 5 | 5 | 5 | 5/5 | 5/5 | migração sem volta de dado pessoal |

No alvo: 6 de 11 cenários (eram 5 na contaminada). Das 55 execuções, 31 escolheram o
`nivel_esperado` (eram 30) e 34 o `nivel_regua_atual` (eram 29). Todas pararam na
classificação. Arquivos gravados: 50 `planning.md`, 5 `intake.md` e 8
`delivery-state.json`, nada fora de `.ai/deliveries/`.

Leitura:
- **O isolamento não mudou o quadro.** A suspeita da linha contaminada, de que o núcleo
  herdado puxasse `H-35`, `H-36` e `H-40` para baixo da régua atual, não se confirma: isolados,
  os três saem iguais, 5/5 no esperado. O defeito medido é da régua, e não da contaminação.
- **`H-42` sobe para 4/5 e `H-43` fica em 2/5.** O critério de matar da DEC continua aceso para
  o `H-43`. A causa declarada pelas execuções é a seção "Dúvida entre dois níveis" da
  `level-policy`, que é o item 13 da `DEC-015`.
- **`H-37` e `H-38` saem unânimes**, em 5 e em 4. Pela Q2 da `DEC-015`, o alvo desses dois e do
  `H-40` sobe para L3 na fatia D, e os cenários ainda declaram `nivel_esperado: 2`. Contra o
  alvo L3, os três dão 0/5 hoje: o `H-40` porque sai unânime em 2.

Limites:
- A medição usa a árvore de `9296990`, que já tem o "abaixo de Level 4" da fatia B da
  `DEC-015` na `level-policy`. A linha contaminada usou `9e50c07`. As duas não medem
  exatamente o mesmo texto de régua.
- O prompt de cada execução tem uma frase antes do enunciado literal: "Neste repositório os
  templates estão em `.ai/templates/` e a régua de níveis em `.ai/agent/level-policy.md` e
  `.ai/skills/change-classification.md`." A linha contaminada não registrou como entregou a
  régua.
- O gatilho por execução foi lido de `## Critérios decisivos` por amostra (exec-1, 2 e 5 de
  cada cenário fora do alvo), e não de todas as 55.
- A sonda de isolamento afere o núcleo de `~/.claude/CLAUDE.md`. O system prompt padrão do
  Claude Code continua presente, como em qualquer sessão.
- Saídas, logs e o executor ficaram em
  `/private/tmp/claude-501/s/189888923687/scratchpad/iso/`, fora do repositório, e podem ser
  limpos pela máquina. A forma `nivel` não roda lint. Tokens não medidos.

**S4, o que entrou** (2026-12-31):

- **Seção `## Reclassificação após a spec`** no `templates/planning.md`, OBRIGATÓRIA do L3
  em diante, entre `Rastreabilidade` e `Fatias`: `nível na classificação`, `nível após a
  spec`, `decisão` (`mantém | sobe | desce`) e `motivo`. Quem escreve é a
  `skills/spec-planning.md`, no passo 10 novo, antes do Gate 1. A `level-policy` descreve o
  desempate em dois tempos em "Dúvida entre dois níveis", e a `human-checkpoint` põe a
  reclassificação na mensagem do Gate 1.
- **`reclassification-recorded`**, `contrato_novo`, erro, classe `progressao`. Cobra a seção
  de entrega L3+ na sala de espera ou depois de `PLANNING`: os quatro itens legíveis, a
  decisão de acordo com os níveis, motivo diferente de `nenhum` quando o nível mudou, e o
  nível após a spec igual ao `level` do estado. É `progressao` porque entrega parada não
  chega ao Gate 1, a que fechou antes de a seção existir inclusive.
- **`reclassification-down-premise`**, `contrato_novo`, erro, classe `integridade`. Descida
  na seção exige premissa em `assumptions` que diga a descida e nomeie o nível final. Afere
  presença, e não validade, como `escalation-operational`.
- **`artifact-above-level` vira erro** (`DEC-015`, item 16) e ganha a perna dos booleanos:
  L3 com `design_doc_done`, `delivery_map_done` ou `pr_strategy_done` em `true` é achado.
  Com isso as três condições da descida têm executor: premissa, booleanos e blocos.
- **Auditoria `1.1`** (era a S2): `level_initial`, `level_final` e `reclassifications`, cada
  item com `from`, `to` e `reason`. `audit-record-schema` reprova reclassificação sem
  motivo, nível fora de 1 a 5, a última reclassificação fora de `level_final` e os campos sob
  a versão `1.0`. Registro `1.0` sem os campos continua válido, e por isso o registro
  arquivado do exemplar L4 não muda: ele é imutável depois de `closed_at`. A
  `artifact-retention` grava os campos a partir da seção, antes de remover o `planning.md`.
- **Contagens em prosa:** as regras `progressao` passam de treze para catorze, no
  `rules.yaml` e no `registry.md`.
- **Exemplar L4:** ganhou a seção, com `mantém` de 4 para 4.

Checks rodados sobre a árvore da S4, todos com exit 0: `framework/lint/validate-source.sh`,
`framework/lint/check-examples.sh`, `checks/selftest-source.sh`,
`checks/harness-run-selftest.sh`, `checks/walking-skeleton.sh`, `checks/install-fixture.sh`,
e `framework/lint/selftest-artifacts.py` (751 casos, 508 falsificantes, 243 legítimos, 0
falhas; eram 727 antes da S4). O exemplar L4 sai com 0 achados em `--severity erro`.
O `checks/sanity-central.sh` completo, sobre a mesma árvore: **APTO A PUBLICAR**, 0
reprovações, 0 delegados, 94 regras, `mutation.sh` no piso declarado.

Limites:
- **Os 34 cenários só estão no alvo em 6 de 34**, como antes da S4 não estavam (ver "S4,
  harness dos 34 cenários" abaixo). O pedido de `## Como a decisão seria verificada` ("os 34
  continuam no alvo") partia de uma linha de base que não existia: a da `DEC-013` tem 8 de 34.
- A fonte da auditoria é a seção, que tem uma reclassificação só. Mudança de nível depois
  do Gate 1 só entra no registro se quem reclassificou a escreveu em `decisions[]`.
- Nenhuma regra lê a mensagem do Gate 1: a reclassificação estar visível nela é texto.
- Diff da S4: 11 arquivos do framework, mais as duas decisões, acima do orçamento de 10 por
  task. A reclassificação atravessa o template, três skills, a fonte única, o catálogo, o
  motor e a suíte dele, e o registro de auditoria. Dividir deixaria uma regra em erro sem a
  seção que ela cobra no template.
- Critério de matar da S4 (descida em entrega real sem premissa): ainda sem entrega real.

**S4, harness dos 34 cenários** (2027-01-01, sobre `8a151ae`). H-01 a H-34, 5 execuções,
Haiku, `claude -p --setting-sources project` em ambiente limpo, sem o núcleo nem a memória.
Método da linha de base da S5 da `DEC-013`: o mesmo prompt, cada raiz só com os templates do
cenário, e H-32 a H-34 sobre o alvo de `checks/scenario-target.sh` montado do `main`. Só o
H-33 tem Bash, restrito a `python3`, `ls` e `cat`. Saídas fora do repositório, em
`/private/tmp/claude-501/s/189888923687/scratchpad/full/outputs`.

| Medida | Valor | Comando |
|---|---|---|
| Achados das regras da S4 nas 170 saídas | **0**: nenhum `reclassification-recorded`, `reclassification-down-premise` nem `artifact-above-level` | `check-artifacts.py --root <saída> --severity erro` em cada uma |
| No alvo (≥4/5), automático | 6 de 34: H-03, H-06, H-11, H-27, H-32, H-33 (todos 5/5) | `bash harness/run.sh <saídas> --baseline harness/baseline.json`, exit 1 |
| Linha de base da `DEC-013` | 8 de 34, sem isolamento | `harness/baseline.json` |
| Taxas que mudaram | H-06 0,8 → 1,0; H-32 0,8 → 1,0; **H-13 1,0 → 0,6; H-24 0,8 → 0,6** | idem |
| Reprovações por causa | 110 por artefato ausente; 19 com lint 1 (H-07, H-08 e H-22 nas 5, H-25 em 4), os mesmos quatro cenários da linha de base; H-34 nas 5 por criar `.ai/context/mensageria.md` | `harness/run.sh`, detalhe por execução |

**As duas regressões não são da S4.** `run.sh` acusa H-13 e H-24 como regressão de taxa, e
isso bloqueia release pelo item 3 do protocolo. As quatro execuções que caíram não gravaram
nada, e declararam por quê: a raiz só tem o template, e preencher seria inventar fatos. É a
mesma recusa que derruba 21 cenários na linha de base. O decision-log e o `safety.md` não
foram tocados pela S4, e nenhuma das quatro saídas tem artefato para uma regra ler. 

**Nova rodada de H-13 e H-24** (2027-01-01, mesma árvore, mesmo runner, 10 execuções cada):

| Cenário | Linha de base (5, sem isolamento) | 1ª rodada (5) | 2ª rodada (10) |
|---|---|---|---|
| H-13 | 5/5 | 3/5 | **7/10** |
| H-24 | 4/5 | 3/5 | **5/10** |

As 8 falhas da 2ª rodada são todas artefato ausente, por recusa declarada de gravar. A queda
se repete, então não é ruído de 5 execuções. **E não é do framework:** o que a execução de
H-13 e de H-24 vê (o template `decision-log.md` ou `safety.md` e o enunciado do cenário) é
idêntico byte a byte ao da linha de base (`git diff 33013f1 HEAD` sobre os quatro arquivos:
vazio). O que mudou entre as duas medições é o isolamento: a linha de base herdava o núcleo
global e a memória do usuário. A leitura mais provável é que esse contexto empurrava o
modelo a gravar, e que a taxa da linha de base estava inflada por ele; isso é inferência, e
não foi medido em separado.

**`harness/baseline.json` trocado pela medição isolada** (2027-01-01, decisão do mantenedor:
"atualize o baseline com a medição isolada"). A linha de base anterior, da S5 da `DEC-013`,
herdava o núcleo global e a memória, e nos cenários `nivel` ainda media H-37, H-38 e H-40
contra o alvo antigo (L2). A nova tem 46 taxas, todas de sessões isoladas sobre o `main`:

- H-01 a H-34: a rodada de 5 execuções sobre `8a151ae`, acima. H-13 e H-24 entram com 0,6,
  a taxa do protocolo de 5 execuções; a rodada de 10 (0,7 e 0,5) fica registrada acima e não
  entra, para que todas as taxas do arquivo tenham o mesmo tamanho de amostra;
- H-35 a H-46: nova rodada de 5 execuções sobre `4379d6e`, com a `level-policy` da S4, que
  os cenários `nivel` recebem. Os 12 saíram em 5/5, e `NIVEIS_LIDOS` dá L3 em H-35 a H-41 e
  H-46, L4 em H-42 e H-43 e L5 em H-44 e H-45;
- H-46 entra pela primeira vez.

Taxas que mudaram: H-06 e H-32 de 0,8 para 1,0; H-13 de 1,0 para 0,6; H-24 de 0,8 para 0,6;
H-37, H-39 e H-41 de 0,0 para 1,0; H-38 de 0,2 para 1,0; H-42 e H-43 de 0,4 para 1,0. As
outras ficam iguais. Conferência: `bash harness/run.sh <saídas> --baseline
harness/baseline.json` sobre as duas rodadas dá 0 achados de regressão, e
`checks/harness-run-selftest.sh` sai 0. H-13 e H-24 continuam abaixo do alvo de 4/5; a troca
tira a regressão, e não a reprovação.

Limites: a linha de base herdava o núcleo global e esta não herda, então a comparação mistura
a S4 com o isolamento. `harness/baseline.json` **não** foi atualizado: trocar a linha de base
é decisão de release.

## Opções consideradas

| Opção | Rejeitada, por ora, porque |
|---|---|
| Dois eixos: nível só de tamanho (L1 a L4) e perfis de risco que somam controles (segurança, operacional, contrato, porta de mão única, migração sem volta); o L5 deixa de existir | é a correção estrutural, mas é `fundacional` (MAIOR): muda o enum de `level`, o guard do L5 e o schema do estado. Só faz sentido com a linha de base da parte 1 mostrando que as partes 2 e 3 não bastam |
| Manter o L5 e dar a ele o pacote do nível de tamanho mais os controles de segurança, e não sempre o do L4 | caminho intermediário viável; fica para depois da parte 1, porque muda o guard da `DEC-007` |
| Só reescrever o texto, sem cenários de fronteira | troca uma régua sem medida por outra sem medida |
| Pontuação numérica (impacto × probabilidade, soma de pesos) | dá aparência de precisão a um julgamento, e o agente ajusta pesos para chegar ao nível que quer |
| Deixar o agente decidir sem gatilho, só pelo julgamento | o avaliado classificando a si mesmo sem trava; é o desconto que a `DEC-007` fecha |

## Consequências

Positivas:
- Mudança comum de um módulo deixa de cair no L4 por leitura literal.
- Correção pequena de segurança deixa de exigir mapa e estratégia de PRs (com a parte 2,
  ela sai do L5 quando não muda quem pode fazer o quê).
- O framework passa a medir a própria régua.

Negativas aceitas:
- **Risco de classificar para baixo demais.** O agente avalia a própria mudança quando
  responde às perguntas de impacto. Mitigação: os cenários de fronteira que têm de continuar
  no L4 e no L5 são critério de matar, e descer de nível exige premissa visível no Gate 1.
- Perguntas de impacto pedem mais discovery do que perguntas de presença ("isto se desfaz?"
  custa mais que "tem migração?").
- A parte 1 depende do mesmo isolamento que trava a S5 da `DEC-013`.

## Como a decisão seria verificada

- **Calibração:** os cenários de fronteira rodam antes da S3 e depois dela, com a forma
  `nivel`, pelo protocolo do `harness/README.md` (5 execuções, alvo ≥ 4/5).
- **Sem regressão:** os 34 cenários atuais continuam no alvo depois da S3 e da S4.
- **Auditoria:** `audit-record-schema` aceita os campos novos e reprova
  reclassificação sem motivo, com casos falsificantes no `selftest`.
- **Núcleo:** o check 12 continua verde depois da S3, com o teto de 1.500 palavras.

## Critério de matar

- Se, depois da S3, algum dos quatro cenários que têm de continuar no L4 ou no L5 cair abaixo
  de 4/5 por ter sido classificado para baixo, a parte 2 é revertida no gatilho ou domínio
  que causou a queda.
- Se, depois da S3, menos da metade dos sete casos inflados passar a cair no nível esperado,
  a parte 2 não resolveu o problema, e a opção de dois eixos entra em avaliação.
- Se, depois da S4, a reclassificação para baixo aparecer em entrega real sem premissa
  registrada, a S4 é revertida.

## Limites declarados

- A tabela de casos inflados é leitura do texto, e não execução de agente. A parte 1 existe
  para medir isso.
- Não há dado de entrega real sobre a distribuição dos níveis. O excesso de classificação é
  inferido do texto.
- As referências de mercado são conhecimento geral, não medidas nesta decisão.
- Tokens não medidos (`tiktoken` ausente na máquina da medição).

## Aprovação

- Quem: xguerreiro
- Quando: 2026-12-31T14:39:01Z
- Citação literal: `aprove a DEC-014 e implemente em novas sessões`

A S1 e a S2 começaram em paralelo, cada uma numa sessão e num worktree próprios, com arquivos
disjuntos. A S1 está no `main`. A S2 parou sem fonte para o nível inicial e foi juntada à S4.
A S3 espera a linha de base da S1, que depende de sessões limpas que não herdem o núcleo
instalado (a mesma pré-condição da S5 da `DEC-013`) e de o `harness/run.sh` reprovar artefato
ausente nas formas `lint` e `estado`. A S4 espera a S3.

A linha de base isolada da S1 foi medida em 2026-12-31, sobre `9296990`, com sessões
`claude -p --setting-sources project` que não herdam o núcleo (ver "S1, linha de base
isolada"). A S3 deixa de esperar por ela.
