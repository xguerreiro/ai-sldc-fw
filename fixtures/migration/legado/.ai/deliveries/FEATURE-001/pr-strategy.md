# Estratégia de PRs — FEATURE-001

## PRs planejados

| PR | Tasks | O que torna revisável sozinho | Ordem de merge |
|---|---|---|---|
| PR-001 | TASK-001 | quem revisa julga uma pergunta só: o claim é gravado antes do efeito? O diff tem o ciclo, o claim e os testes de deduplicação no mesmo lugar | 1 |

## Dependência entre PRs

- nenhuma: a entrega tem um PR só

## Compatibilidade entre merges

- sim, porque o PR único entra atrás da feature flag `scheduler_campanhas`, desligada no
  merge: entre o merge e o ligamento da flag o repositório não dispara nada

## Dependência externa

- tipo: `bloqueante`
- qual: a migração que cria a tabela `disparo_claim` roda antes do deploy
