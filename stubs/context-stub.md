# Contexto do repositório — `<tema>`

> Um arquivo por tema. Teto de 80 linhas. Arquivos `*.summary.md` são PROIBIDOS:
> o resumo vive na seção `## Resumo` deste arquivo.
> Fora do cabeçalho (título + este blockquote) e de `## Resumo`, todo conteúdo está
> em blocos `## Padrão:`. Prosa livre é proibida.
>
> **`status` ausente equivale a `established`.**
>
> **`acknowledged_debt` exige `alternativa:`** com caminho de arquivo **existente** neste
> repositório, ou a declaração literal
> `alternativa: sem alternativa definida — checkpoint obrigatório`.
>
> **Padrão marcado `acknowledged_debt` NUNCA é replicado em código novo.** Havendo
> `alternativa` com caminho, siga-a. Sendo a declaração de checkpoint, abra checkpoint
> humano **antes** de implementar.

## Resumo

<1 a 2 frases: o que este tema cobre e quando vale carregar o arquivo inteiro.>

## Padrão: <nome curto do padrão>

- status: <established | acknowledged_debt>
- evidência: `<caminho real de arquivo neste repositório>`
- descrição: <o que o padrão é, em 1 a 3 frases>
- quando usar: <a situação em que este padrão se aplica>

## Padrão: <nome de um padrão com débito reconhecido>

- status: acknowledged_debt
- evidência: `<caminho real>`
- descrição: <o que o padrão é>
- quando usar: <situação>
- motivo: <por que é débito, objetivamente>
- alternativa: `<caminho de arquivo que exemplifica o certo>`
