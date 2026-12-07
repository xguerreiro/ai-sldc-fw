# REFERÊNCIA — consulta rápida: quem é o dono de cada coisa, e como ler

> **Carregamento:** não é carregado por padrão. Ver
> `.ai/agent/context-loading-policy.md`, seção "Nunca carregar por padrão".
>
> **Modo global:** leia toda referência `.ai/<p>` como `<raiz-global>/<p>`, conforme o bloco
> gerenciado do seu `AGENTS.md`. `.ai/context/`, `.ai/deliveries/` e `.ai/skills/local/`
> continuam no repositório, nos dois modos.

## Por que este arquivo não copia número nenhum

Esta referência **aponta o proprietário** de cada vocabulário e dá o **comando que o lê**.
Ela não reproduz a tabela de níveis, a lista de estados, os enums nem as 80-e-tantas linhas
do catálogo de regras.

O motivo é o mesmo que criou o `.ai/agent/registry.md`: **fonte única**. Um valor copiado
para cá vira um segundo lugar declarando o mesmo contrato, e o segundo é sempre o que fica
velho — num framework anterior desta linhagem uma regra de lint nomeava um marcador de bloco
gerenciado **com outro nome** do que o código escrevia, com `severity: erro`, impossível de
satisfazer, e sobreviveu a várias releases porque nada a executava.

Uma referência que aponta está sempre certa. Uma referência que copia está certa até o
próximo release.

## Quem é dono de quê

| Pergunta | Arquivo proprietário |
|---|---|
| Quais níveis existem, e qual é o orçamento de diff de cada um | `.ai/agent/level-policy.md` |
| Quais estados a entrega tem, e qual guard libera cada transição | `.ai/agent/state-machine.md` |
| Quais são os gates humanos, e quando cada um é obrigatório | `.ai/agent/human-gates.md` |
| Quais esquemas de ID existem (`FEATURE-`, `REQ-`, `TASK-`, `PR-`, `CHK-`, `DEC-`, `FU-`, `RISK-`) e quais nunca são reutilizados | `.ai/agent/registry.md` |
| Qual `schema_version` está vigente, e a regra de tolerância por estado da entrega | `.ai/agent/registry.md` |
| Enums fechados (status, status de task, risco, `final_status`, modo de AI Review, decisão de PR review, status de checkpoint, status e prioridade de follow-up) | `.ai/agent/registry.md`, e os delegados ao esqueleto JSON de `.ai/templates/delivery-state.md` |
| Qual intenção atende qual pedido em linguagem natural | `.ai/agent/delivery-router.md` |
| O que carregar em cada etapa, e o que nunca carregar | `.ai/agent/context-loading-policy.md` |
| A fronteira de cada modo de operação | `.ai/agent/operating-modes.md` |
| O que conta como qualidade, e o que é triagem | `.ai/agent/quality-model.md` |
| As quatro fases de adoção de um time, e as métricas sugeridas | `.ai/agent/adoption-model.md` |
| Cada regra de lint: id, alvo, severidade, executor, classe de isenção | `.ai/lint/rules.yaml` |
| Skills do time, locais a este repositório | `.ai/skills/local/INDEX.md` |

**Nenhum artefato declara enum próprio.** Ou usa um valor do registry, ou aponta o arquivo
proprietário. Encontrando um enum declarado em dois lugares: **pare e reporte**.

## Comandos

Todos consumidos pelo **exit code**. Nenhum gate deste framework é avaliado por inspeção
visual de saída.

```bash
bash .ai/lint/validate.sh --install-check    # a instalação está conforme?
bash .ai/lint/validate.sh                    # modo completo: layout + artefatos + cadeia
python3 .ai/lint/check-artifacts.py --root . --severity erro   # só o motor de artefatos
bash .ai/metrics/verify.sh --root .          # cadeia, âncora da dívida, arquivo morto
bash .ai/metrics/verify.sh --pr <N>          # acrescenta a âncora de PR (exige `gh`)
bash .ai/metrics/collect.sh                  # coletor determinístico de métricas
```

### Como listar as regras, com severidade e executor

O catálogo tem **nome** `.yaml` e **conteúdo** JSON, deliberadamente — é lido com
`json.load`, sem uma linha de parser escrito à mão:

```bash
python3 -c 'import json;d=json.load(open(".ai/lint/rules.yaml"));[print("%-34s %-6s %s"%(r["id"],r["severity"],r.get("executado_por","(declarativa)"))) for r in d["regras"]]'
```

Regra **sem** `executado_por` é **declarativa**: ela descreve o contrato e nenhum script a
verifica. **Regra declarativa nunca pode ser citada como gate.**

A lista canônica do que o motor de artefatos executa de fato:

```bash
python3 .ai/lint/check-artifacts.py --print-rules
```

### Como ler os enums sem copiá-los

O esqueleto vive num bloco de código do template, e é de lá que o motor o extrai — com
`json.loads`, nunca com regex sobre o texto solto. Para ler os enums você faz o mesmo:

````bash
# estados, status de task, risco, status de PR, de checkpoint e de follow-up:
python3 -c 'import re,json;t=open(".ai/templates/delivery-state.md",encoding="utf-8").read();print(json.dumps(json.loads(re.search(r"^```json\s*$(.*?)^```\s*$",t,re.M|re.S).group(1)),ensure_ascii=False,indent=1))'
````

A cerca deste bloco tem **quatro** acentos graves de propósito: o comando contém a cerca de
três que ele procura dentro do template, e uma cerca de três aqui fecharia o bloco no meio
do comando.

## Severidade: o que ela significa

| Situação | Consequência |
|---|---|
| `severity: erro` + classe `contrato_novo` | nasce e permanece em erro; **não** é rampeada |
| `severity: erro` **sem** `executado_por` | **recusado pelo gate do repositório central** — a regra se apresentaria como gate e não correria |
| classe `portada` / `portada_aviso` | severidade governada por uma variável única do runner, e a promoção depende de **lista de não-conformidades colhida em entregas reais**, nunca de versão anunciada |
| classe de isenção `progressao` | silencia em entrega `closed`/`frozen` — a regra existe para impedir que a entrega *avance* sem gate, e entrega parada não avança |
| classe de isenção `integridade` | **nunca** silencia |
| achado sobre caminho de classe REPOSITÓRIO | **aviso** no install-check, **erro** no modo completo |

## Classes de propriedade de arquivo

| Classe | O que é seu, o que é do framework |
|---|---|
| FRAMEWORK | `.ai/agent`, `.ai/skills` (exceto `local`), `.ai/templates`, `.ai/commands`, `.ai/lint`, `.ai/metrics`, `.ai/docs` — **substituídos** no upgrade |
| REPOSITÓRIO | `.ai/context`, `.ai/deliveries`, `.ai/skills/local` — criados **uma vez**, **nunca tocados** |
| HÍBRIDO | `AGENTS.md` — só o bloco `aisldc:managed` é atualizado |

**Nunca copie arquivo do framework à mão para dentro de `.ai/`.** A divergência é apagada
sem aviso pelo próximo instalador, e a regra `no-framework-files-in-ai` acusa o caso em que
ela é visível.

## As três paradas, e como distingui-las

| Parada | Causa | Como sai |
|---|---|---|
| **gate pendente** | o artefato existe e está pronto; falta decisão humana | a resposta do humano, pela intenção "atualizar checkpoint" |
| **nível acima do instalado** | o artefato **não existe** nesta versão | decisão humana de conduzir fora do framework |
| **conflito entre fontes** | duas fontes da hierarquia discordam | o humano decide qual vale |

## A regra de ouro

Nenhuma trava entra sozinha. Toda regra de lint, guard ou gate só está completa com as
três peças, na mesma entrega:

1. **executor real** — `executado_por` apontando para um script que existe e executa;
2. **caso falsificante** — um artefato que a regra **tem** de reprovar, com assert por **id
   da regra E fragmento da mensagem**;
3. **exemplar conforme** — um artefato legítimo que passa, usado como few-shot.

Falta de (1) produz regra que se apresenta como gate e não roda. Falta de (2) produz mutante
vivo por construção. Falta de (3) ensina o erro por few-shot.

## Troubleshooting

`.ai/docs/PROBLEMAS.md`, por sintoma.
