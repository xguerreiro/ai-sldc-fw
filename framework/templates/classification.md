# Classificação — <objeto da mudança>

> **Como usar este template.** Toda seção está marcada `(OBRIGATÓRIA)` ou
> `(OPCIONAL — <condição que a torna obrigatória>)`. **Seção opcional não aplicável é
> deletada**, nunca preenchida com `N/A`: seção vazia com rótulo ensina que o artefato tem
> conteúdo onde não tem, e passa a ser preenchida por reflexo nas próximas vezes.
>
> **Esta nota de uso, e toda nota em citação (`>`) deste arquivo, é deletada no artefato
> preenchido:** ela instrui quem preenche, não quem lê o resultado.
>
> Fonte única dos níveis e do orçamento de diff: `.ai/agent/level-policy.md`. Este artefato
> **não** repete os números da tabela — aponta o nível e o orçamento aplicável.

## Nível e risco (OBRIGATÓRIA)

- nível: `<1 | 2 | 3 | 4 | 5>`
- risco: `<baixo | médio | alto>`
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

## Premissas (OBRIGATÓRIA)

Toda decisão tomada sem perguntar ao humano vira premissa escrita e contestável. `nenhuma`
é resposta válida.

- <premissa>

## Exceção de escalada (OPCIONAL — obrigatória quando um L3 permaneceu L3 por ser filtro simples sobre comportamento já coberto e testado)

- comportamento já coberto: <qual>
- teste que o cobre: `<caminho/do/teste.ext>`
- premissa registrada: <por que o filtro não introduz gatilho de escalada>

## Parada por nível acima do instalado (OPCIONAL — obrigatória quando o nível é 3 ou mais, ou quando há contrato, schema, segurança, dado sensível ou operação crítica)

- nível encontrado: `<3 | 4 | 5>`
- o que falta nesta versão do framework instalada: <nomes reais dos artefatos e gates ausentes>
- caminho que seria seguido se existissem: <uma frase>
- o que fica descoberto se a mudança for feita assim mesmo: <uma frase>
