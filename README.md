# AI SLDC Framework

Governança de entrega de software assistida por IA, **proporcional ao risco**, em PT-BR,
distribuída como arquivos: sem registry, sem serviço, sem dependência de runtime. Se
instala copiando arquivos para dentro do repositório que vai usá-lo.

Versão corrente: ver `LATEST`.

> **Estado nesta versão (v1.0.0):** o framework é **adotável por um repositório que não é
> o seu**. O `AGENTS.md` e o `.ai/context/` deixaram de ser preenchidos à mão: há um prompt
> de onboarding executável, com **evidência obrigatória**.
>
> **Afirmação sobre o repositório sem citação de arquivo real é proibida.** Um `.ai/context/`
> com padrões plausíveis e inventados é **pior que um vazio**: ele é carregado como verdade
> em toda entrega seguinte, e o agente passa a replicar um padrão que não existe. As cinco
> regras de contexto cobram a **existência em disco** do caminho citado, o formato do stub e
> o teto de linhas — e o cenário `H-34` do harness reprova quem cria arquivo para um tema que
> o repositório não tem.
>
> **O agente nunca executa o instalador.** "Atualiza o framework" é intenção roteada: o
> agente reporta a versão atual lida do lock, as entradas do changelog entre as duas
> **classificadas**, as entregas abertas que vão bloquear — e **apresenta o comando**. O
> instalador sobrescreve arquivos do framework no repositório de alguém.
>
> **O time tem um slot que o upgrade não atropela.** `.ai/skills/local/` é classe
> REPOSITÓRIO, com índice e gatilho por skill, e as três peças do mecanismo são indivisíveis.
> Skill local **não** sobrepõe gate: contradição é conflito, e a resposta é parar e reportar.
> Ver `docs/decisions/DEC-009-slot-de-skills-locais.md`.
>
> **Sanity check é script, não checklist.** Na linhagem de origem eles eram documentos de 80
> linhas em markdown, "executados" por leitura — e uma rodada de verificação encontrou o
> repositório central **não apto** com 11 reprovações que ninguém tinha visto.
>
> **Métrica mede entrega, nunca pessoa. E número sem fonte é fabricação.** Vale também para
> as métricas de **adoção** de `.ai/agent/adoption-model.md`: elas medem o processo, nunca
> pessoas, e **nunca são gate**. Ver `docs/decisions/DEC-008-metrica-mede-entrega.md`.

## Mapa de diretórios

### Para começar

Se esta é a sua primeira vez usando o framework, leia
[`framework/docs/PRIMEIROS-PASSOS.md`](framework/docs/PRIMEIROS-PASSOS.md). O documento
explica o modelo mental, a instalação, os níveis de mudança, os checkpoints e os primeiros
pedidos em linguagem natural. Depois consulte [`framework/docs/GUIA.md`](framework/docs/GUIA.md)
para o fluxo operacional e [`framework/docs/REFERENCIA.md`](framework/docs/REFERENCIA.md)
para a referência técnica.

| Caminho | Propriedade | O que é |
|---|---|---|
| `framework/` | payload | o que é instalado no filho: `framework/<p>` → `.ai/<p>` |
| `framework/agent/` | FRAMEWORK | vocabulário e políticas lidas pelo agente, inclusive o `registry.md` e o `adoption-model.md` |
| `framework/skills/` | FRAMEWORK | os procedimentos: uma skill por etapa operacional |
| `framework/commands/` | FRAMEWORK | os comandos, um por etapa |
| `framework/templates/` | FRAMEWORK | templates dos artefatos, inclusive o **esqueleto JSON** do estado da entrega |
| `framework/lint/` | FRAMEWORK | catálogo de regras, motor de lint, suíte adversarial e verificadores |
| `framework/metrics/` | FRAMEWORK | `verify.sh` em **quatro camadas** (cadeia offline, âncora de PR, âncora da dívida, imutabilidade do arquivo morto) e `collect.sh`, o coletor determinístico |
| `framework/docs/` | FRAMEWORK | documentação de **funcionamento** (`GUIA.md`, `REFERENCIA.md`, `PROBLEMAS.md`), instalada como `.ai/docs/` e **nunca carregada por padrão** |
| `framework/examples/` | payload, **não instalado** | exemplares conformes para few-shot, incluindo uma entrega Level 4 inteira de `NEW` a `DONE` |
| `install.sh` | central | instalação e upgrade **por-repo** |
| `install-global.sh` | central | instalação **global**, travada em tag, uma vez por máquina |
| `init-project.sh` | central | inicializa um projeto para o modo global, **sem copiar o framework** |
| `stubs/` | central | arquivos criados **uma vez** no filho (classe REPOSITÓRIO e HÍBRIDO) |
| `onboarding/` | central | `PROMPT.md`: gera `AGENTS.md` e `.ai/context/` com **evidência obrigatória** |
| `migrations/` | central | mecanismo de migração entre versões. **Nenhuma migração concreta existe**: a `v1.0.0` é o piso |
| `checks/` | central | suítes executáveis do repositório central, inclusive os dois sanity checks |
| `fixtures/` | central | alvos sintéticos de teste, versionados |
| `harness/` | central | nivelamento de modelo fraco: cenários, executor e protocolo |
| `docs/decisions/` | central | decisões registradas (`DEC-NNN-<slug>.md`) |
| `.github/workflows/` | central | CI |
| `MANIFEST.md` | central | **fonte única** da distribuição |
| `EVOLUTION.md` | central | níveis de mudança, ritual de release e o **backlog com gatilho** |

**Propriedade, nos repositórios filhos:** FRAMEWORK é **substituído** no upgrade;
REPOSITÓRIO (`.ai/context`, `.ai/deliveries`, `.ai/skills/local`) é criado **uma vez** e
**nunca tocado**; HÍBRIDO (`AGENTS.md`) tem só o bloco `aisldc:managed` atualizado.

`framework/lint/validate-source.sh` vive no payload mas **não é instalado**: verifica o
repositório central. Ver `MANIFEST.md`, seção "Exclusões dentro do payload".

## Os dois modos de instalação

Eles **não convivem no mesmo repositório**, e isso é guard, não convenção: com os dois
ativos existem duas cópias do framework em versões possivelmente diferentes, e qual delas o
agente carrega passa a depender da **ordem de leitura** — a resposta muda sem nada mudar em
disco. O `init-project.sh` bloqueia o uso misto e explica as duas saídas.

| | **Por-repo** | **Global** |
|---|---|---|
| Onde mora o payload | `.ai/` dentro do repositório | `~/.ai-sldc-framework/framework`, uma vez por máquina |
| Versionado com o repositório | **sim** — o time vê o upgrade no diff | não |
| Versões diferentes por repositório | **sim** | não: uma tag para todos |
| Como o agente o alcança | caminho relativo `.ai/…` | symlink no diretório de convenção do agente |
| Comando | `install.sh <tag>` | `install-global.sh <tag>` + `init-project.sh` por projeto |
| Lock | `.ai/framework.lock` | `~/.ai-sldc-framework/.global-install.lock` (`mode: global`) |

Nos **dois** modos, `.ai/context/`, `.ai/deliveries/` e `.ai/skills/local/` ficam no
repositório e são do time.

### Por-repo

Na **raiz** do repositório que vai receber o framework:

```bash
AISLDC_SOURCE=<url-ou-caminho-do-repo-do-framework> bash install.sh v1.0.0
```

A tag é obrigatória. O script é apenas o bootstrap: o conteúdo instalado vem sempre do
clone da tag pedida, nunca da árvore de trabalho onde o script está.

O que a instalação faz, em ordem: recusa rodar fora da raiz de um repositório git →
bloqueia se houver entrega ativa ou estado em formato não-JSON → clona a tag → roda
migração, se houver → sincroniza os caminhos FRAMEWORK → cria os caminhos REPOSITÓRIO
**uma vez** → atualiza **só** o bloco `aisldc:managed` do `AGENTS.md` → grava
`.ai/framework.lock` → roda o install-check e **falha** se ele reprovar.

Upgrade é a mesma linha com outra tag. Arquivo de classe REPOSITÓRIO
(`.ai/context`, `.ai/deliveries`, `.ai/skills/local`) sobrevive intacto; o bloco
gerenciado do `AGENTS.md` é atualizado e tudo fora dele é preservado.

### Global

Uma vez por máquina:

```bash
AISLDC_SOURCE=<url-ou-caminho-do-repo-do-framework> bash install-global.sh v1.0.0
```

Ele clona ou atualiza o framework em `~/.ai-sldc-framework/`, faz `git fetch --tags`, e
**faz checkout da TAG** — tag inexistente falha em voz alta, e nome de branch também: ponto
móvel do histórico não é instalação reproduzível. Depois, para cada agente detectado pelo
diretório de convenção, cria um **symlink** para o payload e injeta o bloco
`aisldc:managed` no arquivo de convenção global daquele agente. **Caminho existente que não
é symlink nunca é sobrescrito** — ali é território do usuário.

Rodar duas vezes com a mesma tag não produz mudança além do lock.

Então, na raiz de **cada** repositório que vai usar o framework:

```bash
bash ~/.ai-sldc-framework/init-project.sh
```

Ele cria `AGENTS.md` (do stub global), `.ai/context/`, `.ai/deliveries/` e
`.ai/skills/local/` — e **não** copia o framework.

**Limite do modo global:** o bloco gerenciado do `AGENTS.md` carrega o caminho **absoluto**
da raiz global, e esse arquivo é versionado com o repositório. Em outra máquina — outro
usuário, outro `$HOME` — o caminho não existe, e a correção é rodar `init-project.sh` ali:
ele reescreve **só** o bloco gerenciado. É a troca que o modo global faz: uma cópia do
payload por máquina em vez de uma por repositório, ao preço de um caminho que é da máquina.
O modo por-repo não tem esse problema, porque nele o payload é relativo (`.ai/…`) e vai no
mesmo commit.

### Depois de instalar: o onboarding

O `AGENTS.md` nasce com placeholders e o `.ai/context/` nasce com o template do formato. O
que os preenche é `onboarding/PROMPT.md`, rodado na raiz do repositório instalado. A regra
que organiza aquele prompt é uma só: **toda afirmação sobre o repositório cita caminho de
arquivo real**, e comando que não foi executado não entra.

### Verificar

```bash
bash .ai/lint/validate.sh --install-check                 # a instalação está conforme?
bash checks/sanity-install.sh --root <repo>               # o repositório está apto a operar?
```

O segundo é o gate da adoção: install-check, lint completo, `AGENTS.md` preenchido com
comandos **verificados**, `.ai/context/` com ao menos um tema conforme, e o índice do slot
de skills do time presente.

### Atualizar

Em linguagem natural, no agente: *"atualiza o framework"*. **O agente não roda o
instalador** — ele reporta a versão atual, o que muda entre as duas versões com a
classificação de cada entrada, o que vai bloquear, e apresenta o comando. Ver
`.ai/skills/framework-upgrade.md`.

## Como as versões funcionam

`vMAIOR.MENOR.PATCH`: **MAIOR** = quebra de contrato na fundação · **MENOR** =
aditivo/compatível · **PATCH** = correção de texto. Os níveis de mudança e o ritual de
release estão em `EVOLUTION.md`; `LATEST`, o topo do `CHANGELOG.md` e a tag git anotada
são confrontados por check automático.

Tag publicada nunca é movida. Release reprovado na primeira instalação gera **tag de
correção**, nunca ajuste manual no repositório filho.

## Regra crítica — caminhos de runtime no conteúdo

O conteúdo dos artefatos do payload referencia **caminhos de runtime** (`.ai/agent/...`),
que é a forma instalada no filho. Nunca reescreva uma referência interna de artefato para
`framework/...`: quem lê aquele texto é um agente rodando no repositório filho, onde
`framework/` não existe.

**A partir da `v1.0.0` isto tem executor: o check 10.** Antes dela a regra dependia de
disciplina — e a disciplina falhou em **39 lugares**, medidos no momento em que o check
nasceu. A única exceção é referência a caminho que **não é instalado**
(`framework/examples/`, `framework/lint/validate-source.sh`,
`framework/lint/check-examples.sh`): ali `.ai/...` seria uma mentira, porque o arquivo não
existe no filho. A lista de exclusões é **derivada do `install.sh`**, nunca escrita à mão.

**No modo global o payload não está em `.ai/`.** A convenção de escrita não muda: o payload
continua escrevendo `.ai/<p>`, e o bloco gerenciado do `AGENTS.md` daquele projeto declara a
raiz onde ler. Uma declaração, em vez de dois conjuntos de caminhos que driftam.

## Gates

```bash
bash framework/lint/validate-source.sh          # 14 checks de auto-consistência
python3 framework/lint/selftest-artifacts.py    # suíte adversarial do motor de lint
bash framework/lint/check-examples.sh           # 5 passos: conformidade dos exemplares
bash checks/mutation.sh                         # mede o furo da suíte (piso 85%)
bash checks/install-fixture.sh                  # 8 passos contra repositório cobaia
bash checks/walking-skeleton.sh                 # 7 passos: composição da máquina de estados
bash checks/harness-run-selftest.sh            # 9 casos: o veredito do harness/run.sh morde
bash checks/new-delivery-selftest.sh            # o gerador de esqueleto de entrega
bash checks/sanity-central.sh                   # o central está apto a publicar? (depois da tag)
```

Os nove rodam em CI a cada `push` e `pull_request`, em passos separados, sem `|| true` e
sem consumo de saída por `tail`: o resultado é o exit code.

Os três checks que entraram na `v1.0.0` são os que fecham o ritual de release:

- **check 9 — paridade de artefato.** Todo template tem exemplar em `framework/examples/` e
  é citado por ≥1 skill. Template órfão é FAIL nos dois sentidos: sem exemplar, a terceira
  peça da regra de ouro falta; sem skill, o framework sabe validar um artefato que não sabe
  pedir.
- **check 10 — nenhum caminho de source em artefato de payload.** Esta é a regra crítica de
  caminhos, e até a `v1.0.0` ela **dependia de disciplina**. Medido no momento em que o
  check nasceu: **39 ocorrências** em sete arquivos do payload. A lista de exclusões
  legítimas é derivada do `install.sh`, nunca escrita à mão.
- **check 11 — honestidade de idioma.** Nome de arquivo, id de regra, chave e enum do schema
  do estado: inglês, ASCII, sem acento. **Dois limites estão declarados no cabeçalho do
  check** em vez de fingidos como cobertura — as chaves do próprio catálogo e os internos dos
  executores estão em português, e os enums de propriedade de template markdown são prosa
  PT-BR acentuada. Os dois estão no backlog **com gatilho** do `EVOLUTION.md`.
- **check 12 — núcleo autossuficiente (`DEC-012`).** O bloco gerido dos dois stubs tem no
  máximo 1.500 palavras, a tabela de níveis igual à de `framework/agent/level-policy.md`,
  só ponteiros para arquivos que existem e as seções de níveis, intenções e carga completa
  idênticas nos dois modos de instalação.
- **check 13 — o runtime não conta a própria história (`DEC-012`).** Nenhuma citação de
  versão (`vX.Y.Z`) em `framework/agent/` nem em `framework/skills/`. Histórico de versão é do
  `CHANGELOG.md`, das `DEC-*` e do `EVOLUTION.md`.
- **check 14 — ponteiro de seção resolve (`DEC-013`).** Todo ponteiro `arquivo#Título` em
  `framework/` nomeia um cabeçalho que existe no arquivo apontado.


`checks/sanity-central.sh` e `checks/sanity-install.sh` entraram na `v1.0.0` e **invocam** os
gates em vez de duplicá-los. Eles existem porque executar um gate e conferir que o
repositório está **apto** são coisas diferentes: na linhagem de origem os sanity checks eram
documentos de 80 linhas em markdown, "executados" por leitura, e uma rodada de verificação
encontrou o repositório central **não apto** com 11 reprovações que ninguém tinha visto.

`check-examples.sh` entrou na `v0.9.0`, e o motivo é direto: **exemplar não-conforme ensina
o erro por few-shot**. Ele é a terceira peça da regra de ouro — executor real, caso
falsificante, exemplar conforme — e é a única das três que apodrece em silêncio, porque
ninguém a executa.

`walking-skeleton.sh` aponta para `framework/examples/exemplar-l4-completo/` desde a
`v0.9.0`: o fixture descartável que ele lia (`fixtures/walking-skeleton/`) foi **deletado**
quando o último estágio do ciclo passou a existir.

### Como retomar uma entrega

```bash
bash .ai/lint/validate.sh                       # modo completo, no repositório filho
```

Em linguagem natural, no agente: *"onde paramos?"*, *"retome a entrega"*. A rota carrega
**somente** o estado e, no máximo, o único artefato que `next_action` aponta.

Toda regra de lint só está completa com as três peças, na mesma entrega: **executor real**
(campo `executado_por` no catálogo apontando para um script que existe e roda), **caso
falsificante** na suíte adversarial (com assert por id da regra **e** fragmento da
mensagem) e **exemplar conforme**. Regra com `severity: erro` e sem `executado_por` é
recusada pelo check 5 — ela se apresentaria como gate e não correria.

O harness de nivelamento (`harness/run.sh`) **não** roda em CI: gerar os outputs depende de
rodar um modelo, e isso é manual. O cálculo e o veredito são executáveis.
