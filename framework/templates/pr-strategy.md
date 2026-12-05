# Estratégia de PRs — <entrega>

> Existe para que a revisão seja possível, não para organizar o trabalho do autor.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".

## PRs planejados (OBRIGATÓRIA)

| PR | Tasks | O que torna revisável sozinho | Ordem de merge |
|---|---|---|---|
| PR-<NNN> | TASK-<NNN> | <1 frase> | <n> |

## Ordem de merge e motivo (OBRIGATÓRIA)

> Por que esta ordem e não outra. "Dependência" exige dizer qual.

- PR-<NNN> antes de PR-<NNN> porque <motivo>

## Compatibilidade entre PRs (OBRIGATÓRIA)

- O repositório fica funcional entre os merges: <sim, porque … | não, e a janela é …>
- Feature flag ou caminho desligado: <mecanismo ou "não aplicável">

## Dependência externa (OPCIONAL — obrigatória se algum PR depende de outra entrega, deploy ou migração)

| PR | Depende de | Tipo |
|---|---|---|
| PR-<NNN> | <entrega, deploy, migração> | <bloqueante \| preferencial> |
