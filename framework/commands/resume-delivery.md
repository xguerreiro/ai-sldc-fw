# resume-delivery — retomar entrega

> Documentação de superfície para o humano. A lógica está em
> `.ai/skills/resume-delivery.md`; este arquivo não decide nada.

## Quando usar

Quando o trabalho já começou numa sessão anterior e você quer saber **onde paramos** sem
reabrir a entrega inteira.

## Exemplo de uso em linguagem natural

```text
Continue a feature.
```

```text
Onde paramos na FEATURE-001?
```

```text
Retome a entrega.
```

Os atalhos `continue`, `retome` e `onde paramos` existem e são equivalentes.

## Comportamento esperado

- Lê `.ai/deliveries/<delivery-id>/delivery-state.json` e o `git log` da entrega (as
  linhas `Delivery:`, `Task:` e `Req:` de cada commit de fatia). Não reabre discovery,
  classificação, fatias nem relatórios: o estado e os commits existem justamente para que a
  retomada não custe a entrega inteira.
- Quando o estado e o git discordam, **vale o commit**: commit é fato, nota é intenção. A
  divergência aparece na resposta, com o commit que vale.
- Responde com: a entrega, o `status` em que parou, o estágio, o nível e o risco, a
  contagem de tasks por situação, os pontos abertos e o **próximo passo**.
- O próximo passo vem do campo `next_action` do estado, **literalmente**. Não é reescrito
  nem "melhorado": quem gravou o estado tinha contexto que a retomada não tem.
- Carrega, no máximo, **um** artefato além do estado — o que o `next_action` aponta.
- **Não re-planeja** e **não transiciona** o estado. Retomar é leitura; executar o próximo
  passo é outra passada pelo roteador.

## Quando ele para e pergunta

- **Mais de uma entrega aberta** (`final_status` nulo): pergunta qual, em vez de escolher.
- **`next_action` vazio ou placeholder**: diz que o estado está incompleto e pergunta, em
  vez de inventar o próximo passo.
- **Estado em formato ou lugar errado** (`delivery-state.md`, ou um nível mais fundo):
  reporta o caminho encontrado como achado e não o usa como fonte.
- **Estado que não se compreende** (JSON inválido, chave duplicada, campo em forma
  inesperada): para e reporta. Resumo construído sobre leitura parcial parece informação e
  não é.

## Quando ele não retoma

Entrega com `final_status` em `closed` ou `frozen` **não é retomada**: ele diz que está
encerrada e em que estado terminou. Reabrir entrega fechada é decisão humana.
