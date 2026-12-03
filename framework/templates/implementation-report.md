# Relatório de implementação — <TASK-NNN>

> **Nome do arquivo da instância: `implementation-report-TASK-NNN.md`**, dentro de
> `.ai/deliveries/<delivery-id>/` — por exemplo `implementation-report-TASK-001.md`.
> O nome é contrato, não preferência: o verificador encontra este artefato por padrão
> de nome. Instância fora do padrão existe em disco e é **invisível ao lint**, que é a
> pior combinação possível — artefato presente e governança ausente, com aparência de
> conformidade.

> **Como usar este template.** Toda seção está marcada `(OBRIGATÓRIA)` ou
> `(OPCIONAL — <condição que a torna obrigatória>)`. **Seção opcional não aplicável é
> deletada**, nunca preenchida com `N/A`.
>
> **Esta nota de uso, e toda nota em citação (`>`) deste arquivo, é deletada no artefato
> preenchido:** ela instrui quem preenche, não quem lê o resultado.
>
> Nenhum número deste relatório é estimado. Contagem de arquivos, exit code e nome de teste
> são **medidos**; métrica estimada é fabricação.

## Diff planejado × diff real (OBRIGATÓRIA)

| | Planejado | Real |
|---|---|---|
| arquivos | `<n>` | `<n>` |
| lista | `<caminhos>` | `<caminhos>` |

- divergência: <uma frase; `nenhuma` é resposta válida>
- orçamento do nível: conforme `.ai/agent/level-policy.md` — <dentro | excedido>

## Critérios de aceite com evidência (OBRIGATÓRIA)

Um critério por linha, cada um com a evidência que o observa. Critério sem evidência conta
como não cumprido.

| Critério | Evidência | Situação |
|---|---|---|
| <critério> | `<nome do teste \| saída de comando \| caminho:linha>` | `<cumprido \| não cumprido>` |

## Resultado da verificação (OBRIGATÓRIA)

- comando executado: `<comando>`
- exit code: `<0 | n>`
- falhas atribuídas a esta mudança: `<nome por nome, ou "nenhuma">`

## Baseline (OBRIGATÓRIA)

Falhas pré-existentes **capturadas no passo 0**, na árvore limpa, antes da primeira
alteração.

- exit code na árvore limpa: `<0 | n>`
- falhas pré-existentes: `<nome por nome, ou "nenhuma">`
- falhas que o baseline explica e que seguem falhando: `<lista, ou "nenhuma">`

> Sem baseline capturado antes, **nenhuma** falha pode ser classificada como pré-existente:
> declare a ausência e trate toda falha como falha da mudança.

## Achados incidentais (OBRIGATÓRIA)

O que foi notado fora do escopo e **não** foi corrigido. `nenhum` é resposta válida.

- <achado> — `<caminho:linha>` — <por que ficou fora>

## Arquivos tocados fora do planejado (OBRIGATÓRIA)

`nenhum` é resposta válida — e é o resultado esperado.

| Arquivo | Justificativa | Autorizado por |
|---|---|---|
| `<caminho>` | <por que foi inevitável> | `<quem autorizou, e quando>` |

## Correções colaterais (OPCIONAL — obrigatória quando alguma falha do baseline parou de falhar)

- `<nome do teste>` — <por que esta mudança o consertou>

## Justificativa de estouro do orçamento (OPCIONAL — obrigatória quando o número de arquivos reais excede o orçamento do nível)

- arquivos reais: `<n>` · orçamento do nível: <conforme `.ai/agent/level-policy.md`>
- por que a task não se divide: <uma frase concreta>
- alternativa de quebra avaliada e descartada: <uma frase>

## Limites desta verificação (OPCIONAL — obrigatória quando algo exigido não pôde ser verificado)

- <o que não foi verificado> — <por que> — <o que fica descoberto>
