# <TASK-NNN> — <objetivo em uma frase>

> **Nome do arquivo da instância: `task-card-TASK-NNN.md`**, dentro de
> `.ai/deliveries/<delivery-id>/` — por exemplo `task-card-TASK-001.md`.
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
> O checklist de Definition of Ready usa **`- [ ]` e nada mais**. Não é estética: a partir
> da F6 existe uma regra que cruza o `definition_of_ready` do estado da entrega com os itens
> **desmarcados** deste card. Outro marcador de caixa quebra esse cruzamento.

## Objetivo (OBRIGATÓRIA)

<Uma frase. Se precisar de duas, a task está grande: quebre.>

## Arquivos permitidos (OBRIGATÓRIA)

> Lista **fechada**. Sem curinga, sem "etc.", sem "e correlatos". Arquivo que não está aqui
> não é tocado — e, se precisar ser, a task para e pede autorização ou se quebra.

- `<caminho/do/arquivo.ext>`
- `<caminho/do/teste.ext>`

## Fora de escopo (OBRIGATÓRIA)

> **Não pode ficar vazia.** O que **não** será feito nesta task, mesmo que apareça no
> caminho. Lista vazia aqui significa que a fronteira não foi pensada.

- <o que fica de fora>
- <o que fica de fora>

## Critérios de aceite (OBRIGATÓRIA)

Testáveis. Cada critério precisa dizer **como** se observa que foi cumprido.

- <critério> — observável por: `<nome do teste | comando | caminho:linha>`
- <critério> — observável por: `<nome do teste | comando | caminho:linha>`

## Comando de verificação (OBRIGATÓRIA)

Executável, copiável, nada de pseudo-comando.

```bash
<comando de verificação desta task>
```

## Orçamento de diff esperado (OBRIGATÓRIA)

- nível da mudança: `<1 | 2>`
- arquivos previstos: `<n>`
- orçamento do nível: conforme `.ai/agent/level-policy.md` (fonte única — este card não
  repete os números da tabela)

## Definition of Ready (OBRIGATÓRIA)

- [ ] objetivo cabe em uma frase
- [ ] lista de arquivos permitidos é fechada e cada caminho existe ou será criado por esta task
- [ ] fora de escopo não está vazio
- [ ] todo critério de aceite tem forma observável declarada
- [ ] o comando de verificação foi executado na árvore limpa e o baseline está registrado
- [ ] nenhuma pergunta aberta que mude contrato, regra de negócio, risco, rollout/rollback ou divisão
- [ ] a classificação é Level 1 ou 2 e não há contrato, schema, segurança, dado sensível ou operação crítica envolvidos

## Baseline da verificação (OBRIGATÓRIA)

Capturado na árvore limpa, **antes** da primeira alteração. Sem ele nenhuma falha poderá ser
chamada de pré-existente.

- exit code na árvore limpa: `<0 | n>`
- falhas já existentes: `<nome por nome, ou "nenhuma">`

## Premissas (OPCIONAL — obrigatória quando alguma decisão foi tomada sem perguntar ao humano)

- <premissa, escrita de forma contestável por quem lê>

## Dependências (OPCIONAL — obrigatória quando a task depende de outra task, PR ou decisão)

- `<TASK-NNN | PR-NNN | DEC-NNN>` — <relação em uma frase>
