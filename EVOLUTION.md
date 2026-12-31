# EVOLUTION — níveis de mudança e ritual de release

## Níveis de mudança

| Nível | O que toca | Processo |
|---|---|---|
| trivial | typo, clareza de texto | commit direto |
| normal | template, skill, exemplo, lint, stub | PR + gates verdes + entrada no CHANGELOG |
| fundacional | `framework/agent/registry.md`, esquemas de ID, schema do estado, MANIFEST | normal + decision-log + bump **MAIOR** |
| fundacional-aditivo | adição a arquivo da fundação que **não** altera nem remove contrato existente (novo guard, campo opcional com default seguro) | normal + decision-log + bump **MENOR** |

MAIOR = quebra de contrato na fundação · MENOR = aditivo/compatível · PATCH = correção
de texto.

O nível `fundacional-aditivo` **existe desde a origem** do framework, e não como remendo
posterior. Sem ele, acrescentar um guard novo ou um campo opcional com default seguro
custaria bump MAIOR, o que torna o custo de endurecer a fundação indistinguível do custo
de quebrá-la — e o resultado previsível é que ninguém endurece nada.

## Ritual de release

Verificado por executor, não por disciplina. Cada passo abaixo **nomeia o seu executor**:
passo sem executor nomeado é passo que depende de alguém lembrar, e essa é a definição de
não-gate.

| # | Passo | Executor | Como o resultado é lido |
|---|---|---|---|
| 1 | Gates locais verdes | `framework/lint/validate-source.sh` (**13 checks**), `framework/lint/selftest-artifacts.py`, `framework/lint/check-examples.sh`, `checks/selftest-source.sh`, `checks/mutation.sh`, `checks/install-fixture.sh`, `checks/walking-skeleton.sh` — **todos invocados por `checks/sanity-central.sh`**, que é o executor de aptidão do repositório central | exit code, nunca inspeção visual |
| 2 | Toda mudança tem entrada no `CHANGELOG.md`, classificada `aditiva \| compatível \| breaking` | check 7 de `validate-source.sh` (7a) | entrada sem classificação é **achado**: ausência não é "não é breaking" |
| 3 | Entrada `breaking` exige incremento do **MAIOR** | check 7 de `validate-source.sh` (7a) | exit code |
| 4 | `LATEST` == topo do `CHANGELOG.md` == **tag git anotada** | check 4 de `validate-source.sh` | exit code; tag leve é FAIL |
| 5 | Tag publicada nunca é movida — erro gera tag de correção nova | nenhum executor possível | **declarado como limite**: é disciplina de quem publica, porque o repositório não enxerga o histórico de tags do remoto |
| 6 | Toda decisão citada (`DEC-NNN`) tem arquivo em `docs/decisions/` | check 7 de `validate-source.sh` (7b) | exit code; varre **todo** arquivo de texto do repositório |
| 7 | Toda regra de lint tem executor real, caso falsificante e exemplar conforme | checks 5 e 6 de `validate-source.sh` | exit code; `severity: erro` sem `executado_por` é recusado |
| 8 | O esqueleto ambulante não tem lacuna pendente, e nenhum stand-in sobrevive | `checks/walking-skeleton.sh --check` | exit code; o `GAPS.md` deixou de existir na `v0.9.0`, quando o burndown fechou |
| 9 | **Todo template tem exemplar e é citado por >=1 skill** | check 9 de `validate-source.sh` | exit code; template órfão é FAIL nos dois sentidos |
| 10 | **Nenhum artefato do payload referencia caminho de source** (`framework/…`) | check 10 de `validate-source.sh` | exit code; a lista de exclusões legítimas é derivada do `install.sh` |
| 11 | **Nenhum identificador com acento ou palavra em português** — nome de arquivo, id de regra, chave e enum do schema do estado | check 11 de `validate-source.sh` | exit code; dois limites declarados no cabeçalho do check |
| 12 | **O repositório central está apto a publicar** — os passos acima mais a honestidade do catálogo, a proveniência da versão e as três peças da regra de ouro | `checks/sanity-central.sh` | exit code; rodado **depois** da tag, porque o passo 4 só fecha com a tag existindo |
| 13 | **Um repositório filho está apto a operar** — install-check, lint completo, `AGENTS.md` preenchido com comandos verificados, `.ai/context/` com tema conforme, índice do slot local presente | `checks/sanity-install.sh` | exit code; é o gate da adoção, e precisa de um repositório instalado como alvo |
| 14 | **O leitor do catálogo é único e fail-closed** — nenhum executor abre `rules.yaml` com `json.load` puro, e na ausência do leitor nenhum cai para ele em silêncio | `checks/selftest-source.sh` | exit code; cada caso roda sobre **clone descartável** e o passo 5 confronta a árvore real com `diff -r` |

Os passos 12 e 13 **invocam** os outros em vez de duplicá-los, e existem porque executar um
gate e conferir que o repositório está apto são coisas diferentes. Na linhagem de origem os
sanity checks eram documentos de 80 linhas em markdown, "executados" por leitura: uma rodada
de verificação encontrou o repositório central **não apto** com 11 reprovações que ninguém
tinha visto — porque ler uma checklist e executá-la são atividades diferentes, e só uma
delas tem exit code.

O passo 5 é o único sem executor, e está marcado como tal em vez de listado junto com os
outros como se fosse verificado. Num framework anterior **dois** passos deste ritual eram
anunciados como verificados sem nenhum script atrás: uma release saiu com duas seções
`### breaking` e bump MENOR, e uma decisão autodeclarada `fundacional` sem arquivo. O
`EVOLUTION.md` dizia a regra certa. Dizer não é executar.

### O passo 14 existe porque os checks de fonte não tinham quem os falsificasse

Até a `v1.0.0` o framework tinha suíte adversarial para o **motor** (`selftest-artifacts.py`,
que monta artefatos num temp e confronta `check-artifacts.py`) e **nenhuma** para os checks
do repositório central. A consequência foi medida, não suposta: o catálogo era lido por
**quatro** executores, cada um com o seu `json.load` puro, e `json.load` resolve chave
duplicada ficando com a última **em silêncio** — uma chave repetida dentro de uma regra
podia virar a `severity` ou a `classe` dela sem nada acusar, no gate que guarda a
honestidade do catálogo. O defeito foi descoberto na F3 **por acidente**, numa prova de
mutação deliberada, e sobreviveu seis versões com a justificativa escrita de que "a trava
exigiria caso falsificante, e o check 5 não tem mecanismo de fixture de catálogo".

O conserto era de seis linhas. O que faltava era o aparato — e aparato que falta é defeito
que dura. É por isso que o passo 14 é um passo do ritual e não uma nota: quem acrescentar
check de fonte sem caso falsificante repete a história, e agora há onde o caso morar.

**Limite declarado:** a suíte nasceu cobrindo **um** defeito-alvo — o leitor do catálogo e
os quatro sítios que o chamam — e na `v1.1.1` passou a **dois**, com a fronteira esquerda do
prefixo de source no check 10 (passo 4c). O segundo entrou pela regra deste passo e não por
exceção a ela: mexer em check de fonte custou o caso falsificante **e** o caso legítimo, que
ali é a metade que impede alargar a fronteira até reabrir o furo.
O passo 5 dela imprime o que está e o que **não** está coberto,
e o quarto sítio (`sanity-central.sh`) é confrontado estruturalmente em vez de por execução,
porque invocar o `sanity-central` por caso arrastaria os gates inteiros para dentro da
suíte. Confronto estrutural é piso, não contrato completo, e está dito como tal.

### O mutation local e o mutation da CI medem a mesma coisa por caminhos diferentes

Localmente, `bash checks/mutation.sh` faz a medição **completa** e emite o veredito do piso
— é o passo 1 do ritual e não mudou.

Na CI a mesma medição roda **shardada**: 4 fatias em paralelo (`--shard I/4 --out`) mais um
job de agregação (`--aggregate`) que soma e decide. **O veredito do piso é do agregador, e
só dele**: fatia que julga a própria taxa é um gate diferente do declarado.

Os dois caminhos foram confrontados na `v0.5.0` e chegaram ao mesmo número — 182/187 — com a
mesma lista de mutantes vivos. Quando divergirem, o defeito é no sharding e não no piso:
confronte rodando a medição completa localmente.

**Consequência para a proteção de branch:** os jobs `mutation-aggregate` **e**
`sanity-central` têm de estar entre os checks obrigatórios. Exigir só `gates` deixaria de
fora **os dois vereditos que o `gates` não carrega** — o piso de mutation e a aptidão a
publicar —, e o aparato que mede o furo da suíte ficaria verde por não ser olhado, que é a
classe de defeito que o passo 7 deste ritual existe para não ter.

`sanity-central` entrou na `v1.0.0` e roda com `--delegated mutation`: ele depende de
`gates` e de `mutation-aggregate`, e **declara na saída** que o veredito do piso não saiu
dele. Delegação não é dispensa — é a diferença entre "não medi" e "medi em outro lugar, e
digo onde".

### A ordem importa: `sanity-central.sh` roda DEPOIS da tag

O passo 4 do ritual confronta `LATEST` == topo do `CHANGELOG.md` == **tag git anotada**.
Antes de a tag existir, esse confronto reprova **corretamente** sobre um estado transitório —
o `LATEST` já diz a versão nova e a tag ainda não foi criada. É o mesmo vermelho verdadeiro e
sem defeito que o push sequencial produz.

Consequência operacional: `bash checks/sanity-central.sh` é rodado **depois** de
`git tag -a`, e é o único momento em que a proveniência da versão pode fechar. O script diz
isso em voz alta quando a tag falta, em vez de reprovar sem explicar.

### Push de branch e tag é atômico

```bash
git push --atomic origin <branch> <tag>
```

O `ci.yml` dispara em `push` sem filtro de ref. Push sequencial (branch primeiro, tag
depois) abre uma janela em que o check 4 reprova **corretamente** sobre um estado
transitório: o `LATEST` já diz a versão nova e a tag ainda não existe no remoto. O
vermelho é verdadeiro e o defeito é inexistente — o pior tipo de vermelho, porque ensina
a ignorar o gate. Isso já aconteceu duas vezes nesta linhagem.

### Isenção declarada: `HANDOFF.md`

`HANDOFF.md` é andaime de continuidade entre sessões, declarado no próprio arquivo como
**não-payload**, e **não tem entrada no `CHANGELOG.md`**. Abrir release PATCH para
atualizar nota de continuidade seria a cerimônia que o princípio anti-cerimônia proíbe.

A isenção vale **só** para esse arquivo e **só** enquanto ele existir. Ela está aqui, e
não no próprio `HANDOFF.md`, porque isenção que mora no arquivo isento é autoconcedida.
Quando o andaime deixar de ser útil, o arquivo morre e esta seção sai com ele. O que a
isenção **não** cobre: `HANDOFF.md` continua sujeito ao check 7, e citar `DEC-NNN` sem
arquivo em `docs/decisions/` reprova a partir dele como de qualquer outro arquivo.

## Fundação congelada

É de nível `fundacional` — portanto exige decision-log e bump MAIOR para mudar:

- `framework/agent/registry.md`;
- os **esquemas de ID** (`FEATURE-`, `REQ-`, `TASK-`, `PR-`, `CHK-`, `DEC-`, `FU-`,
  `RISK-`), incluindo a regra de não reutilização de `DEC-` e `REQ-`;
- o **schema do estado da entrega**, incluindo a `schema_version` vigente e a regra de
  tolerância;
- o **mapeamento do MANIFEST** (`framework/<p> → .ai/<p>`) e as classes de propriedade
  de arquivo;
- os **nomes dos artefatos e templates**, inclusive o nome do marcador
  `aisldc:managed`;
- a **lista de gates humanos e a condição de obrigatoriedade de cada um**
  (`framework/agent/human-gates.md`). Acrescentar gate é aditivo; **alterar a condição de
  um gate existente é `fundacional`** — mexer em "quando o humano aprova" é mexer no
  contrato de governança, não na documentação dele.

Adição a qualquer um desses arquivos que não altera nem remove contrato existente é
`fundacional-aditivo`: decision-log sim, bump MENOR.

No framework de origem a fundação foi declarada "congelada" **depois** de já estar
congelada de fato, e cada correção posterior custou bump MAIOR. O congelamento é
declarado aqui, na primeira versão, para que o custo seja conhecido antes de ser pago.

## Depois da `v1.0.0` — backlog COM GATILHO

A `v1.0.0` fecha o escopo. Os itens abaixo foram deliberadamente **não** feitos, e cada um
tem **gatilho de reabertura**: item sem gatilho volta como escopo infinito, e a forma mais
confiável de um framework crescer para sempre é ter uma lista de "seria bom" sem critério
de quando.

**Implementar um destes sem o gatilho é fora de escopo, e o gatilho é parte da decisão.**

| Item | Gatilho de reabertura |
|---|---|
| Promover regras de classe `portada` e `portada_aviso` de `aviso` para `erro` | lista de não-conformidades colhida em **~15 entregas reais**. Ver `docs/decisions/DEC-002-rampa-de-severidade.md`: data de calendário não é critério |
| Julgamento semântico de citação de aprovação, além da blocklist fechada de paráfrase | a **primeira falsificação observada em entrega real** — não em simulação, não em cenário de harness |
| Julgamento de âncora de independência da AI Review | a existência de mecanismo de sub-agente com **id verificável** por quem lê o artefato |
| Adaptador para uma segunda plataforma de agente, além dos stubs de convenção | segunda plataforma **em uso real no time** — e então com geração **derivada** do stub único e check de sincronia, nunca uma segunda representação escrita à mão |
| Padrões-alvo de arquitetura (`direction.md`): o que o repositório **quer** ser, não o que é | **~15–20 entregas rodadas** E o mesmo achado incidental aparecendo **3+ vezes** |
| Harness totalmente automatizado | o custo da execução manual exceder o da automação. Hoje a dívida é de 5 execuções × número de cenários, e gerar os outputs depende de rodar um modelo |
| Renomear os identificadores em português que o check 11 **não** afere: as chaves do catálogo (`regras`, `executado_por`, `classe_isencao`, `vigencia_erro`), os internos dos executores, e a chave `obrigatorio` do schema do estado | a **primeira migração concreta** em `migrations/`. Renomear chave de schema é `fundacional` (bump MAIOR + decision-log) **e** quebra sem caminho de volta enquanto não houver migração que converta o estado dos filhos — e a `v1.0.0` é o piso, sem versão anterior a migrar |
| Enums de propriedade de template markdown em inglês ASCII (`aditiva \| compatível \| breaking`, o veredito da revisão de risco, `baixo \| médio \| alto`, `permanente \| arquivo morto \| transitório`) | evidência, colhida em entrega real, de que a forma acentuada produziu não-conformidade. Eles são **prosa escrita à mão por humano** dentro de um artefato em PT-BR, e o motor já aceita a forma sem acento |
| Ensinar o check 7b a reconhecer subárvore de repositório fictício em `framework/examples/` | um segundo exemplar precisar de decision log com id que **não** exista na raiz. Hoje a coincidência de número é deliberada e está declarada em `framework/examples/README.md` |
| Executor para "o comando do `AGENTS.md` foi realmente executado" | hoje `# verificado: ok` é afirmação do agente sobre o próprio trabalho, conferida pelo operador do harness (`H-33`). O gatilho é um mecanismo que capture a saída da execução de forma que o artefato possa citá-la como âncora |
| Governança de contrato entre repositórios — ver `docs/decisions/DEC-011-contrato-versionado-e-breaking-cruzado-proibido.md`, em `proposta` | a **primeira mudança de contrato real** com consumidor em repositório distinto. O que retém o item é a **ausência do caso real**, não a do mecanismo: a proposta vigente roda inteira em um repositório só, sem fixture de duas árvores e sem CI cruzada — a primeira redação, que exigia as duas, está rejeitada na própria decisão. E o item **morre** se o time consolidar os repositórios ou publicar o contrato com resolução de dependência fail-closed na CI de cada consumidor |

### Por que o item multi-repo governa o CONTRATO, e não a topologia

O item acima está escrito como **governança do contrato** em vez de plano que atravessa
repositórios, e a forma é parte do gatilho — não detalhe de redação.

A razão de não existir nível acima da entrega é a mesma que faz o passo 5 deste ritual ser
declarado sem executor em vez de listado junto com os outros: **a unidade de governança é a
coisa que tem botão de merge.** PR mergeia em um repositório. Um nível acima da entrega —
"programa", "épico", estado global — seria unidade de governança sem botão de merge, e
portanto com gates que ninguém consegue impor, mais um estado que diverge do estado das
entregas sem nada acusando. A entrega ser local ao repositório não é limitação a corrigir; é
o que mantém cada gate imponível.

Vale junto a separação que a proposta trata como regra de desenho: **o framework governa, o
harness escalona.** O framework emite restrição legível por um escalonador — arquivos
disjuntos, versão de contrato adotada, follow-up obrigatório de remoção. Ele não cria agente
e não possui fila. Framework que também escalona ganha opinião sobre infraestrutura e morre
junto com ela.

E o item ataca a **ordem**, não a detecção, por um motivo confrontado no próprio repositório:
`framework/skills/contract-check.md` e `framework/skills/breaking-change-detection.md`
declaram que não cobrem consumidor em outro repositório, e a consequência é que
`contract-consumers-evidence` fica **verde** sobre busca executada no repositório errado —
ela exige o comando, e não diz nada sobre o escopo dele. A seção `## Consumidores externos` de
`framework/templates/planning.md`, que existe para conter isso, **não é lida por nenhuma das 86
regras**: é instrução sem executor. Declarar o limite não é cobri-lo.

A primeira redação da `DEC-011` tentava **verificar** a aresta entre repositórios, e por isso
exigia fixture com duas árvores e CI com os dois checkouts. Está rejeitada na própria
decisão, com o motivo: o caminho mais barato e mais forte é tornar a ordem irrelevante —
expand/contract, com a remoção cobrada como follow-up obrigatório pelos mecanismos que já
existem (`state-closed-followup`, `followup-tracked-ref`, `backlog-ref-verifiable`) — em vez
de construir aparato para medir o estrago depois que ele acontece.

## Defesa primária contra release quebrado

A defesa primária contra release quebrado é o **install-check rodando no consumidor**:
`framework/lint/validate.sh --install-check`, executado pelo `install.sh` ao final de
toda instalação e capaz de reprovar a instalação pelo exit code.

Consequência operacional: **release reprovado na primeira instalação gera tag de
correção**, nunca ajuste manual no repositório filho. Ajuste manual no filho produz
divergência que o próximo `install.sh` apaga sem avisar, e deixa o defeito da release
vivo para todos os outros consumidores.

## Histórico retirado do payload (`DEC-012`, parte 2)

O runtime (`framework/agent/`, `framework/skills/`) não conta a própria história, e o check
13 de `validate-source.sh` reprova citação de versão ali. O histórico que saiu do payload na
S6 já estava no `CHANGELOG.md` ou numa `DEC-*`, com uma exceção, registrada aqui:

- antes da consolidação da `v2.0.0`, cada etapa de planejamento tinha template próprio, e
  carregar a etapa de spec custava 54 linhas. Depois dela, `planning.md` é um template só,
  com todas as seções de planejamento no mesmo buffer (texto que estava em
  `framework/agent/context-loading-policy.md`).
