# AI SLDC Framework

Governança de entrega de software assistida por IA, **proporcional ao risco**, em PT-BR,
distribuída como arquivos: sem registry, sem serviço, sem dependência de runtime. Se
instala copiando arquivos para dentro do repositório que vai usá-lo.

Versão corrente: ver `LATEST`.

> **Estado nesta versão (v0.7.0):** o ciclo da task vai até o **merge**, e as duas
> autoavaliações que levavam até lá estão fechadas.
>
> **Autor não é revisor.** A AI Review declara em que modo correu, e a consequência dos dois
> modos é deliberadamente **assimétrica**: `independent` **sem** âncora de independência é
> **erro**; `self_reviewed` é **aviso** — sempre, em toda ocorrência, e **não promovível** por
> nenhuma opção de severidade. Sem essa segunda metade, declarar independência sai mais
> barato que declarar a verdade, e foi assim que o campo passou a medir coragem na linhagem
> de origem.
>
> **"Já estava falhando" deixou de ser uma frase.** O baseline é
> `verification_baseline{}` — comando, instante da captura e a **lista nominal** dos testes
> que já falhavam, capturada antes da primeira task —, e `type: preexisting` só vale para
> teste presente naquela lista.
>
> Três gates têm mecanismo (`framework/agent/human-gates.md`): escopo e contrato (Gate 1),
> decisão técnica (Gate 2) e **PR review** (Gate 3) — que reusa o mesmo registro de
> checkpoint, porque a decisão de merge é decisão humana como as outras duas. O **Gate 4**
> (Learning) segue declarado e sem mecanismo.
>
> O registro de aprovação exige a **citação literal** de quem aprovou e, sempre que o
> repositório tem `gh`, a **âncora externa** — a única camada de evidência que mora fora do
> arquivo que o agente escreve. O Level 3 **passa**, com `planning.gate1_approved` escrito por
> **um** lugar só; o roteador **para em Level 4**, nomeando o nível e os artefatos que faltam.
>
> **Os tetos estão declarados**, e não são poucos: a blocklist de paráfrase é lista fechada
> (18 paráfrases novas, 16 passaram na origem); a âncora de independência é aferida por
> **forma**, não por conferibilidade; e o baseline é aferido pela **presença**, não pelo
> instante. Ver `docs/decisions/DEC-005-aprovacao-verificavel.md` e
> `docs/decisions/DEC-006-autor-nao-e-revisor.md`.

## Mapa de diretórios

| Caminho | Propriedade | O que é |
|---|---|---|
| `framework/` | payload | o que é instalado no filho: `framework/<p>` → `.ai/<p>` |
| `framework/agent/` | FRAMEWORK | vocabulário e políticas lidas pelo agente |
| `framework/lint/` | FRAMEWORK | catálogo de regras, motor de lint, suíte adversarial e verificadores |
| `framework/metrics/` | FRAMEWORK | `verify.sh`: integridade da cadeia de transições do estado (camada 1, offline) |
| `framework/templates/` | FRAMEWORK | templates dos artefatos, inclusive o **esqueleto JSON** do estado da entrega |
| `stubs/` | central | arquivos criados **uma vez** no filho (classe REPOSITÓRIO e HÍBRIDO) |
| `fixtures/` | central | alvos sintéticos de teste, versionados |
| `framework/examples/` | payload, **não instalado** | exemplares conformes para few-shot |
| `checks/` | central | suítes executáveis do repositório central |
| `harness/` | central | nivelamento de modelo fraco: cenários, executor e protocolo |
| `docs/decisions/` | central | decisões registradas (`DEC-NNN-<slug>.md`) |
| `.github/workflows/` | central | CI |
| `MANIFEST.md` | central | **fonte única** da distribuição |
| `EVOLUTION.md` | central | níveis de mudança e ritual de release |
| `install.sh` | central | instalação e upgrade por-repo |

`framework/lint/validate-source.sh` vive no payload mas **não é instalado**: verifica o
repositório central. Ver `MANIFEST.md`, seção "Exclusões dentro do payload".

## Como instalar

Na **raiz** do repositório que vai receber o framework:

```bash
AISLDC_SOURCE=<url-ou-caminho-do-repo-do-framework> bash install.sh v0.7.0
```

A tag é obrigatória. O script é apenas o bootstrap: o conteúdo instalado vem sempre do
clone da tag pedida, nunca da árvore de trabalho onde o script está.

O que a instalação faz, em ordem: recusa rodar fora da raiz de um repositório git →
bloqueia se houver entrega ativa ou estado em formato não-JSON → clona a tag → roda migração, se houver → sincroniza
os caminhos FRAMEWORK → cria os caminhos REPOSITÓRIO **uma vez** → atualiza **só** o
bloco `aisldc:managed` do `AGENTS.md` → grava `.ai/framework.lock` → roda o install-check
e **falha** se ele reprovar.

Upgrade é a mesma linha com outra tag. Arquivo de classe REPOSITÓRIO
(`.ai/context`, `.ai/deliveries`, `.ai/skills/local`) sobrevive intacto; o bloco
gerenciado do `AGENTS.md` é atualizado e tudo fora dele é preservado.

### Verificar uma instalação

```bash
bash .ai/lint/validate.sh --install-check
```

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

## Gates

```bash
bash framework/lint/validate-source.sh          # 8 checks de auto-consistência
python3 framework/lint/selftest-artifacts.py    # suíte adversarial do motor de lint
bash checks/mutation.sh                         # mede o furo da suíte (piso 85%)
bash checks/install-fixture.sh                  # 8 passos contra repositório cobaia
bash checks/walking-skeleton.sh                 # 7 passos: composição da máquina de estados
```

Os cinco rodam em CI a cada `push` e `pull_request`, em passos separados, sem `|| true` e
sem consumo de saída por `tail`: o resultado é o exit code.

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
