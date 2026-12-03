# CHANGELOG

Toda mudança tem entrada aqui, classificada como `aditiva`, `compatível` ou `breaking`.
Entrada `breaking` exige incremento do **MAIOR**. O topo deste arquivo, o conteúdo de
`LATEST` e a tag git anotada são confrontados pelo check 4 de
`framework/lint/validate-source.sh`.

Convenção de versão: MAIOR = quebra de contrato na fundação · MENOR = aditivo/compatível
· PATCH = correção de texto.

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
