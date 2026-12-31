# run-change — implementar a mudança combinada

> Documentação de superfície para o humano. A lógica está em
> `.ai/agent/delivery-router.md` e em `.ai/skills/scoped-implementation.md`; este arquivo
> não decide nada.

## Quando usar

Quando o escopo já está combinado — uma mudança Level 1 acordada, ou uma linha de fatia
com arquivos permitidos — e você quer que a implementação aconteça.

## Exemplo de uso em linguagem natural

```text
Implemente a TASK-001.
```

```text
Pode fazer. Continue de onde paramos.
```

O atalho `implemente` existe e é equivalente.

## Comportamento esperado

- **Confirma o escopo antes de escrever**: nomeia a task e a lista de **arquivos
  permitidos**. Sem fronteira declarada, não implementa — pede a fronteira.
- Confere que o **baseline** da verificação foi capturado na árvore limpa. Se não foi, e a
  árvore já está alterada, declara isso e trata toda falha como falha da mudança.
- Implementa **somente** o que o objetivo descreve, dentro dos arquivos permitidos.
- **Não corrige achado incidental.** Bug vizinho, código morto, nome ruim: tudo vira
  registro no relatório, não correção — a menos que você autorize explicitamente.
- Se precisar tocar arquivo fora da lista, **para antes de tocar** e oferece duas saídas:
  autorização nomeada, ou quebra da task.
- Roda a **verificação definida pela task** — não uma mais fácil de passar — e reporta pelo
  exit code.
- Confere o **orçamento de diff** do nível (`.ai/agent/level-policy.md`). Se exceder, para e
  propõe quebra ou registra justificativa.
- **Fecha a fatia num commit** com as linhas `Delivery:`, `Task:` e `Req:` na mensagem, e só
  depois marca a task como `done` no estado: commit é fato, nota é intenção.
- Entrega um resumo com diff planejado × diff real, critérios de aceite com evidência,
  baseline, achados incidentais e o hash do commit da fatia.
