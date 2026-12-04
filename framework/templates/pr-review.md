# PR Review — PR-<NNN>

> Revisa o DIFF CONCRETO contra task, contrato e padrões. Não substitui a decisão humana de merge.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".

## Escopo (OBRIGATÓRIA)

- Arquivos permitidos pela task: <n>
- Arquivos tocados pelo diff: <n>
- Fora dos permitidos: <lista ou "nenhum">

## Aderência aos critérios de aceite (OBRIGATÓRIA)

| Critério | Atendido | Evidência no diff |
|---|---|---|
| <referência> | <sim \| não \| parcial> | `<arquivo:linha>` |

## Contrato (OPCIONAL — obrigatória se a entrega tem contract-check)

- Divergência em relação ao contract-check: <nenhuma ou descrição>

## Testes (OBRIGATÓRIA)

- Existem testes para os critérios: <sim | não>
- Cobrem o caminho de falha: <sim | não | não aplicável>

## Orçamento de diff (OBRIGATÓRIA)

- Esperado: <n> · Real: <n> · Excesso justificado: <sim | não | não aplicável>

## Riscos não tratados (OBRIGATÓRIA)

- <risco> — <impacto em 1 linha> · ou "nenhum"

## Achados (OBRIGATÓRIA)

| Severidade | Achado | Arquivo |
|---|---|---|
| <bloqueante \| relevante \| menor> | <descrição> | `<arquivo:linha>` |

## Decisão (OBRIGATÓRIA)

> UM único valor do enum. Dois valores na linha é reprovação.

<approve | approve_with_notes | approve_with_required_follow_up | request_changes | needs_human_judgment>
