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
> **O intake é o artefato do Level 2, e só dele.** Em Level 1 nada é criado: a saída correta
> é um resumo na conversa. Do Level 3 em diante o intake **não** existe: as mesmas seções, com
> as de evidência do discovery, abrem o `planning.md`. No Level 2 o discovery é leve e vive na
> conversa.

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
| scheduler novo que escreve ou dispara efeito externo | `<presente \| ausente>` |
| claim / lock / idempotência implementados pela mudança | `<presente \| ausente>` |
| evento novo ou consumidor novo | `<presente \| ausente>` |
| escrita não idempotente que retry, fila ou reprocessamento repetem | `<presente \| ausente>` |
| entidade presa em estado intermediário | `<presente \| ausente>` |
| migração sensível (dado a transformar ou lock que bloqueia escrita) | `<presente \| ausente>` |
| rollback com ação manual além do redeploy | `<presente \| ausente>` |

## O que faria o nível subir (OBRIGATÓRIA)

Lista concreta de condições que, se verdadeiras, elevariam a classificação.

- <condição>
- <condição>

## Fatias (OBRIGATÓRIA)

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
>   é paralela, e paralelas precisam de arquivos disjuntos. Esta coluna é o único lugar
>   da dependência: o estado não a repete.
>
> A linha é a fonte única do objetivo, dos REQ e da dependência da task: o estado guarda
> só o `status` dela. Critérios de aceite **não** se repetem aqui: estão na spec. O
> baseline da verificação vai para o estado; o commit da fatia nomeia a task e os REQ.

| Task | Objetivo | REQ | Arquivos permitidos | Fora de escopo | Verificação | Depende de |
|---|---|---|---|---|---|---|
| TASK-001 | <uma frase> | — | `<caminho/do/arquivo.ext>` | <o que fica de fora> | `<comando>` | — |

## Verificação — TASK-<NNN> (OBRIGATÓRIA — uma por task)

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
