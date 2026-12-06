# AI SLDC Framework

Governança de entrega de software assistida por IA, **proporcional ao risco**, em PT-BR,
distribuída como arquivos: sem registry, sem serviço, sem dependência de runtime. Se
instala copiando arquivos para dentro do repositório que vai usá-lo.

Versão corrente: ver `LATEST`.

> **Estado nesta versão (v0.9.0):** o **ciclo inteiro** tem caminho, de `NEW` a `DONE`. A
> máquina de estados não tem mais nenhuma aresta pendente de fase futura, e os **quatro
> gates humanos** têm mecanismo — o Gate 4 (Learning) foi o último a ganhar o seu.
>
> **Dívida sem âncora externa é dívida decorativa.** Um follow-up com `backlog_ref: "#42"`
> apontando para issue inexistente é **pior que nenhum follow-up**: ele consome a sensação
> de ter tratado o risco e não trata nada. A camada 2b de `.ai/metrics/verify.sh` confere
> que a issue **existe**, e **sem `gh` ela não passa calada** — declara-se não executada,
> nomeia as âncoras sem confronto, e a regra cai para aviso naquela execução.
>
> **A entrega fecha de três jeitos, e um deles é não fechar.** `closed`,
> `closed_with_required_follow_up_tracked` e `blocked_by_required_follow_up`. Fechar com
> dívida obrigatória aberta é achado; **parar é o resultado correto**.
>
> **O repositório preserva conhecimento durável, não o rastro da execução.** A retenção
> classifica cada artefato em permanente, arquivo morto ou transitório — e a **ordem** é
> guard: nada é removido antes de o registro de auditoria existir em disco, porque a remoção
> é irreversível e o registro é a única coisa que sobrevive a ela.
>
> **Métrica mede entrega, nunca pessoa. E número sem fonte é fabricação.** O que o coletor
> não mede sai `null`, que significa "sem fonte"; tendência só com `n >= 10` no level; e o
> relatório **nunca é gate**. A consequência aceita está declarada: ele é menos
> "apresentável" e **não serve para comparar times**. Ver
> `docs/decisions/DEC-008-metrica-mede-entrega.md`.
>
> **O preço do nível crítico continua valendo.** Level 4 exige lente adversarial de spec
> (**antes** do Gate 1), design curto, mapa da entrega, estratégia de PRs e plano de
> rollback quando a entrega é operacional; Level 5 soma a revisão de risco e a aprovação
> humana **ancorada**. Os guards são bloqueantes e **conjuntivos**, e o achado é um por
> campo faltante. Ver `docs/decisions/DEC-007-preco-do-nivel-critico.md`.
>
> **Autor não é revisor.** A AI Review declara em que modo correu, e a consequência dos dois
> modos é **assimétrica**: `independent` sem âncora é **erro**, `self_reviewed` é **aviso** —
> para que declarar a verdade não custe mais que declarar independência que não houve. Ver
> `docs/decisions/DEC-006-autor-nao-e-revisor.md`.

## Mapa de diretórios

| Caminho | Propriedade | O que é |
|---|---|---|
| `framework/` | payload | o que é instalado no filho: `framework/<p>` → `.ai/<p>` |
| `framework/agent/` | FRAMEWORK | vocabulário e políticas lidas pelo agente |
| `framework/lint/` | FRAMEWORK | catálogo de regras, motor de lint, suíte adversarial e verificadores |
| `framework/metrics/` | FRAMEWORK | `verify.sh` em **quatro camadas** (cadeia offline, âncora de PR, âncora da dívida, imutabilidade do arquivo morto) e `collect.sh`, o coletor determinístico |
| `framework/templates/` | FRAMEWORK | templates dos artefatos, inclusive o **esqueleto JSON** do estado da entrega |
| `stubs/` | central | arquivos criados **uma vez** no filho (classe REPOSITÓRIO e HÍBRIDO) |
| `fixtures/` | central | alvos sintéticos de teste, versionados |
| `framework/examples/` | payload, **não instalado** | exemplares conformes para few-shot, incluindo uma entrega Level 4 inteira de `NEW` a `DONE` |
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
bash framework/lint/check-examples.sh           # 5 passos: conformidade dos exemplares
bash checks/mutation.sh                         # mede o furo da suíte (piso 85%)
bash checks/install-fixture.sh                  # 8 passos contra repositório cobaia
bash checks/walking-skeleton.sh                 # 7 passos: composição da máquina de estados
```

Os seis rodam em CI a cada `push` e `pull_request`, em passos separados, sem `|| true` e
sem consumo de saída por `tail`: o resultado é o exit code.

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
