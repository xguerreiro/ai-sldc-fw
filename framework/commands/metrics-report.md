# metrics-report — relatório de métricas das entregas fechadas

> Documentação de superfície para o humano. A lógica está em
> `.ai/skills/delivery-metrics.md`; este arquivo não decide nada.

## Quando usar

Quando alguém pergunta **como as entregas deste repositório têm corrido** — lead time,
custo, qualidade. Nunca para decidir se uma entrega pode fechar, mergear ou ser liberada:
métrica aqui é insumo de conversa, não gate.

## Exemplo de uso em linguagem natural

```text
Como estão as métricas das entregas fechadas?
```

```text
Quanto tempo as entregas Level 4 têm levado, e quanto delas é espera humana?
```

O atalho `relatório de métricas` existe e é equivalente.

## Comportamento esperado

**Lê somente o arquivo morto.** Todos os `.ai/deliveries/_archive/*-audit.json` com o bloco
`metrics`, e **nada mais** — nenhuma entrega em andamento entra no relatório. Entrega aberta
tem lead time que ainda não terminou, e incluí-la produz uma média que cai sozinha no dia
seguinte.

**Registro sem o bloco `metrics` é IGNORADO, e a contagem dos ignorados é declarada.**
"Lido: 12 registros · ignorados por não trazer bloco `metrics`: 3". Registro descartado em
silêncio é a forma mais barata de uma amostra pequena parecer grande.

**Agrupa por level.** Level 2 e Level 5 não se comparam, e misturá-los produz uma média que
não descreve nenhum dos dois.

**Exibe SEMPRE lado a lado — as três, nunca uma:**

| Eixo | O que aparece |
|---|---|
| **lead time** | total, por fase, e **espera humana** separada |
| **custo** | tokens por modelo |
| **qualidade** | `request_changes`, CI verde de primeira, regressões, e a **conversão em dívida** — follow-ups obrigatórios criados vs. fechados |

A espera humana sai **separada** do lead time total de propósito: ela é a parte que o
framework não acelera, e somá-la ao resto faz parecer que o processo é lento onde ele está
apenas esperando uma decisão que é humana por desenho.

**Tendência só com `n >= 10` no level.** P50, P85 e overhead de governança são calculados
**apenas** quando o level tem dez entregas ou mais. Abaixo disso, o relatório imprime os
**dados crus** e a frase literal **"amostra insuficiente para tendência"** — e **nenhuma
narrativa**. Percentil sobre três entregas é aritmética correta sobre amostra que não
descreve nada, e a narrativa em volta dele é a parte que as pessoas lembram.

**Declara `n` em toda visão.** Toda tabela, toda linha agregada, todo número de resumo vem
com a amostra ao lado.

**Campo `null` aparece como "sem fonte", nunca interpolado.** Não há média de vizinhos, não
há "estimado em", não há zero no lugar do vazio. `null` significa que a medição não
aconteceu, e o relatório diz isso.

## Proibições

As três são absolutas. Ver `docs/decisions/DEC-008-metrica-mede-entrega.md` no repositório
do framework.

1. **Nenhum ranking ou recorte por pessoa.** Nem no relatório, nem numa visão "só para
   mim", nem agregada por time pequeno o bastante para reidentificar. O bloco `metrics` não
   carrega identificador de pessoa, e a regra `audit-no-person` existe para que ele não
   passe a carregar.
2. **Nenhum índice composto único.** Não existe nota, score ou selo da entrega. As três
   dimensões aparecem lado a lado porque o que importa é **qual delas mudou**.
3. **O relatório não é gate.** Nenhuma decisão de merge, fechamento ou release sai dele.

## Onde isto para, e como sai de lá

**Com zero registros no arquivo morto, o relatório diz isso e para.** Não estima, não
projeta, não usa entregas abertas como substituto. "Nenhuma entrega fechada com bloco
`metrics`" é um resultado — é a informação de que a medição ainda não começou.

**Com amostra abaixo de dez, o relatório para na tabela crua.** A saída dele não é um
diagnóstico; é um conjunto de números com o `n` ao lado. Quem quiser conclusão a tira, e
assume que a tirou.

**A consequência negativa está aceita e declarada:** este relatório é **menos
apresentável** que um dashboard com um número grande no meio, e **não serve para comparar
times**. Isso é deliberado. Um relatório que comparasse times seria usado para comparar
times, e a medição passaria a descrever o que as pessoas escrevem nos artefatos em vez do
que acontece nas entregas.
