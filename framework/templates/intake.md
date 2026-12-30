# Intake — <objeto da mudança>

> **Nome do arquivo da instância: `intake.md`**, dentro de
> `.ai/deliveries/<delivery-id>/`.
> O nome é contrato, não preferência: o verificador encontra este artefato por nome.
> Instância fora do padrão existe em disco e é **invisível ao lint**, que é a pior
> combinação possível — artefato presente e governança ausente, com aparência de
> conformidade.
>
> **Como usar este template.** Toda seção está marcada `(OBRIGATÓRIA)` ou
> `(OPCIONAL — <condição que a torna obrigatória>)`. **Seção opcional não aplicável é
> deletada**, nunca preenchida com `N/A`: seção vazia com rótulo ensina que o artefato tem
> conteúdo onde não tem, e passa a ser preenchida por reflexo nas próximas vezes.
>
> **Esta nota de uso, e toda nota em citação (`>`) deste arquivo, é deletada no artefato
> preenchido:** ela instrui quem preenche, não quem lê o resultado.
>
> **Regra absoluta deste artefato:** toda afirmação sobre o repositório cita **caminho de
> arquivo real**. Afirmação sem citação é proibida — sem ela o intake descreve um
> repositório plausível em vez deste.
>
> Fonte única dos níveis e do orçamento de diff: `.ai/agent/level-policy.md`. Este artefato
> **não** repete os números da tabela — aponta o nível e o orçamento aplicável.
>
> Em Level 1 o intake **não** é criado: a saída correta é um resumo na conversa. Em Level 2
> ele é criado com as seções de nível, critérios, fatias, verificação, premissas e artefatos
> não gerados; o discovery de Level 2 é leve e vive na conversa.
>
> **Este arquivo consolida o que até a `v1.1.0` eram dois:** `context-discovery.md` e
> `classification.md`. A substituição e o motivo estão em
> `docs/decisions/DEC-010-consolidacao-de-artefatos-de-entrega.md` no repositório do
> framework.

## Nível e risco (OBRIGATÓRIA)

- nível: `<1 | 2 | 3 | 4 | 5>`
- risco: `<low | medium | high | critical>`
- orçamento de diff aplicável: <conforme `.ai/agent/level-policy.md` para o nível acima>

## Critérios decisivos (OBRIGATÓRIA)

Uma frase por critério que **de fato** decidiu o nível. Critério que não pesou não entra.

- escopo: <uma frase>
- camadas atravessadas: <uma frase>
- contrato: <uma frase — alguma borda pública muda? quem consome?>
- schema: <uma frase>
- segurança / dado sensível: <uma frase>
- migração: <uma frase>
- assincronia: <uma frase>
- incerteza: <uma frase — o que ficou desconhecido depois do discovery>

## Gatilhos de escalada avaliados (OBRIGATÓRIA)

Cada gatilho recebe `presente` ou `ausente`. Gatilho não avaliado é escalada não avaliada.

| Gatilho | Avaliação |
|---|---|
| scheduler novo | `<presente \| ausente>` |
| claim / lock / idempotência | `<presente \| ausente>` |
| evento assíncrono | `<presente \| ausente>` |
| risco de duplicidade | `<presente \| ausente>` |
| entidade presa em estado intermediário | `<presente \| ausente>` |
| migração sensível | `<presente \| ausente>` |
| necessidade de rollback operacional | `<presente \| ausente>` |

## O que faria o nível subir (OBRIGATÓRIA)

Lista concreta de condições que, se verdadeiras, elevariam a classificação.

- <condição>
- <condição>

## Estrutura e áreas afetadas (OBRIGATÓRIA)

Só o que a mudança toca. Uma linha por caminho real.

| Caminho | Responsabilidade | O que muda |
|---|---|---|
| `<caminho/do/arquivo.ext>` | <uma frase> | <uma frase> |

## Padrões aplicáveis com evidência (OBRIGATÓRIA)

Cada padrão com `caminho:linha`. Padrão marcado `acknowledged_debt` em `.ai/context/`
**nunca** é replicado em código novo: registre a alternativa a seguir.

| Padrão | Evidência | Status | Alternativa (se débito) |
|---|---|---|---|
| <nome> | `<caminho:linha>` | `<established \| acknowledged_debt>` | `<caminho ou —>` |

## Comandos de build, teste e lint — executados (OBRIGATÓRIA)

Comando que não rodou neste repositório **não** entra aqui. Citação não é execução.

| Comando | Exit code | Observação |
|---|---|---|
| `<comando>` | `<0 \| n>` | <uma frase: o que a execução mostrou> |

## Riscos (OBRIGATÓRIA)

- <risco> — evidência: `<caminho ou execução>`

## Desconhecidos (OBRIGATÓRIA)

O desconhecido é entregável. `nenhum` é resposta válida — e é uma afirmação forte, que só
cabe depois de procurar.

- <o que não foi possível determinar> — <o que foi procurado, e onde>

## Fatias (OPCIONAL — obrigatória em Level 2; em Level 3 e acima ela mora no `planning.md`)

> Uma linha por task, e a linha é a fronteira da task.
> **A linha completa é a Definition of Ready** — task sem linha, ou com célula vazia, não
> está pronta, e o lint acusa (`slice-row-exists` e as três `slice-*` de forma).
>
> - **Arquivos permitidos:** caminhos entre crases, separados por vírgula. Lista fechada:
>   sem `*`, sem `etc.`, sem "e correlatos".
> - **Fora de escopo:** o que fica de fora, em prosa curta. Nunca vazio, nunca `—`.
> - **Verificação:** o comando entre crases, executável e copiável. Pipe dentro da célula
>   é escrito `\|`.
> - **Depende de:** ids de task entre crases, ou `—`. Task sem dependência declarada aqui
>   nem em `blocked_by` é paralela, e paralelas precisam de arquivos disjuntos.
>
> Objetivo e critérios de aceite **não** se repetem aqui: o título está no estado e os
> critérios estão na spec. O baseline da verificação vai para o estado.

| Task | Objetivo | REQ | Arquivos permitidos | Fora de escopo | Verificação | Depende de |
|---|---|---|---|---|---|---|
| TASK-001 | <uma frase> | — | `<caminho/do/arquivo.ext>` | <o que fica de fora> | `<comando>` | — |

## Verificação — TASK-<NNN> (OPCIONAL — obrigatória em Level 2, uma por task; em Level 3 e acima ela mora no `planning.md`)

> Uma seção por task, escrita ao fim da task. O resto do que seria relatório vai na mensagem
> do commit da fatia. As subseções são as que o lint lê (`report-baseline` e
> `report-diff-planned-vs-real`).

### Diff planejado × diff real

| | Planejado | Real |
|---|---|---|
| arquivos | `<n>` | `<n>` |
| lista | `<caminhos>` | `<caminhos>` |

- divergência: <uma frase; `nenhuma` é resposta válida, e arquivo tocado fora do planejado
  é divergência>

### Resultado

- comando executado: `<comando>`
- exit code: `<0 | n>`

### Baseline

- exit code na árvore limpa: `<0 | n>`
- falhas pré-existentes: `<nome por nome, ou "nenhuma">`

> Sem baseline capturado **antes** da primeira alteração, nenhuma falha pode ser chamada de
> pré-existente: declare a ausência e trate toda falha como falha da mudança.

### Critérios de aceite com evidência

| Critério | Evidência | Situação |
|---|---|---|
| <critério> | `<nome do teste \| saída de comando \| caminho:linha>` | `<cumprido \| não cumprido>` |

### Justificativa de estouro do orçamento (OPCIONAL — obrigatória quando os arquivos reais excedem o orçamento do nível)

- arquivos reais: `<n>` · orçamento do nível: <conforme `.ai/agent/level-policy.md`>
- por que a task não se divide: <uma frase concreta>

### Achados incidentais

O que foi notado fora do escopo e **não** foi corrigido. `nenhum` é resposta válida.

- <achado> — `<caminho:linha>` — <por que ficou fora>

## Premissas (OBRIGATÓRIA)

Toda decisão tomada sem perguntar ao humano vira premissa escrita e contestável. `nenhuma`
é resposta válida.

- <premissa> — se falsa, impacto: <1 linha>

## Artefatos não gerados (OBRIGATÓRIA)

A lista **(b)** de `.ai/skills/artifact-selection.md`: o que esta entrega deliberadamente
**não** produz, com o motivo de cada omissão em uma linha. Esta seção é o que torna a
seleção auditável — artefato que simplesmente não apareceu **não** foi decidido.

Em Level 4 e 5 a omissão de artefato de planejamento **não é legítima aqui**: a saída
correta é reclassificar para Level 3 com a premissa registrada. Ver
`.ai/agent/level-policy.md`.

| Seção ou artefato | Motivo da omissão (uma linha) |
|---|---|
| <nome> | <motivo> |

## Consumidores externos (OPCIONAL — obrigatória quando alguma borda pública aparece entre as áreas afetadas)

- `<caminho ou sistema consumidor>` — <como consome> — evidência: `<caminho:linha>`
- se nenhum chamador foi encontrado no repositório, **diga isso** e diga onde procurou:
  ausência de chamador local **não** é prova de ausência de consumidor.

## Decisões arquiteturais relacionadas (OPCIONAL — obrigatória quando a mudança depende de, ou contradiz, uma decisão registrada)

- `<DEC-NNN>` — <relação em uma frase> — `<caminho/do/arquivo.md>`

## Exceção de escalada (OPCIONAL — obrigatória quando um L3 permaneceu L3 por ser filtro simples sobre comportamento já coberto e testado)

- comportamento já coberto: <qual>
- teste que o cobre: `<caminho/do/teste.ext>`
- premissa registrada: <por que o filtro não introduz gatilho de escalada>

## Resíduos encontrados (OPCIONAL — obrigatória quando algo proibido foi encontrado, por exemplo um arquivo *.summary.md em .ai/context/)

- `<caminho>` — <por que é resíduo> — <reportado a quem>

## Parada por nível acima do instalado (OPCIONAL — obrigatória quando o nível é 3 ou mais, ou quando há contrato, schema, segurança, dado sensível ou operação crítica)

- nível encontrado: `<3 | 4 | 5>`
- o que falta nesta versão do framework instalada: <nomes reais dos artefatos e gates ausentes>
- caminho que seria seguido se existissem: <uma frase>
- o que fica descoberto se a mudança for feita assim mesmo: <uma frase>
