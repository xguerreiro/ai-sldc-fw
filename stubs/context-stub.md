# Contexto do repositório

> Padrões reais deste código, escritos para serem lidos por um agente antes de
> implementar. Cada padrão é descritivo, não aspiracional: só entra aqui o que o código
> **já** faz, com evidência de onde. Teto de **80 linhas** por arquivo — acima disso o
> agente lê ruído em vez de contexto.
>
> Arquivos `*.summary.md` são **proibidos** neste diretório: resumo de resumo
> desatualiza sem que nada acuse, e o verificador reprova sua existência.

## Resumo

<3 a 5 linhas: arquitetura em uma frase, camadas, onde moram as regras de negócio, e o
território de maior risco.>

## Padrão: <nome do padrão>

- status: `established`
- evidência: `<caminho/do/arquivo.ext:linha>`
- descrição: <o que o padrão determina, em 1 ou 2 frases.>
- quando usar: <situação concreta em que o agente deve replicar isto.>

## Padrão: <nome do padrão com débito>

- status: `acknowledged_debt`
- evidência: `<caminho/do/arquivo.ext:linha>`
- descrição: <o que o código faz hoje.>
- quando usar: <nunca em código novo; descreva o que fazer no lugar.>
- alternativa: `<caminho/do/arquivo.ext>`
- motivo: <por que é débito: qual dano concreto o padrão causa.>

Para débito sem substituto conhecido, a linha de alternativa é literalmente:

- alternativa: sem alternativa definida — checkpoint obrigatório
