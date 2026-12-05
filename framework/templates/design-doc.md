# Design — <entrega>

> Curto por contrato: teto de 60 linhas. Design que não cabe em 60 linhas indica entrega
> que deveria ser fatiada. Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".

## Problema (OBRIGATÓRIA)

<o que não funciona hoje, em até 3 frases. Sem solução.>

## Abordagem escolhida (OBRIGATÓRIA)

<como, em até 5 frases. Nomeia os componentes tocados.>

## Alternativas descartadas (OBRIGATÓRIA)

> Mínimo 1. Descarte sem motivo é escolha não analisada.

| Alternativa | Descartada porque |
|---|---|
| <nome> | <motivo em 1 linha> |

## Componentes afetados (OBRIGATÓRIA)

| Componente | Caminho | Natureza da mudança |
|---|---|---|
| <nome> | `<caminho real>` | <novo \| alterado \| removido> |

## Fluxo (OBRIGATÓRIA)

```text
<sequência em texto: gatilho → passos → resultado. Inclui o caminho de falha.>
```

## Estado e concorrência (OPCIONAL — obrigatória se há scheduler, fila, lock, claim ou idempotência)

- Quem escreve o quê: <1 linha por escritor>
- Garantia de idempotência: <mecanismo>
- Comportamento sob execução concorrente: <descrição>
- Entidade pode ficar presa em estado intermediário: <não, porque … | sim, mitigado por …>

## Observabilidade (OBRIGATÓRIA)

- Como se percebe que funcionou: <sinal>
- Como se percebe que falhou: <sinal>

## Riscos de projeto (OBRIGATÓRIA)

| Risco | Probabilidade | Impacto | Mitigação |
|---|---|---|---|
| RISK-<NNN> | <baixa \| média \| alta> | <baixo \| médio \| alto> | <ação> |
