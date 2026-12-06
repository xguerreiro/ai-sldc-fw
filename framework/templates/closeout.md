# Closeout — <entrega>

> Fecha a entrega. Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".

## Resultado (OBRIGATÓRIA)

- Entrega: FEATURE-<NNN>
- Objetivo original: <1 frase, copiada da spec>
- Entregue: <o que ficou funcionando, 1 a 3 frases>
- Diferença entre o planejado e o entregue: <descrição ou "nenhuma">

## Requisitos (OPCIONAL — obrigatória em Level 3 ou acima)

| REQ | Atendido | Onde se verifica |
|---|---|---|
| REQ-<NNN> | <sim \| parcial \| não> | <teste, rota, comando> |

## PRs (OBRIGATÓRIA)

| PR | Status | Mudanças pedidas pelo humano |
|---|---|---|
| PR-<NNN> | <merged \| closed> | <n> |

## Verificação final (OBRIGATÓRIA)

- Comando: `<comando>`
- Resultado: <saída resumida>
- Falhas remanescentes: <lista ou "nenhuma">
- Comparação com o baseline: <igual | melhor | pior, e por quê>

## Follow-ups (OBRIGATÓRIA)

> `required_before_closeout: true` BLOQUEIA o fechamento até virar `tracked` com
> `backlog_ref` que aponta para issue existente.

| FU | Título | Prioridade | Obrigatório antes do closeout | Referência |
|---|---|---|---|---|
| FU-<NNN> | <título> | <low\|medium\|high\|critical> | <true \| false> | <#issue ou "pendente"> |

## Riscos residuais (OBRIGATÓRIA)

| RISK | Descrição | Tratamento | Aceito por |
|---|---|---|---|
| RISK-<NNN> | <descrição> | <mitigado \| aceito \| transferido para FU-NNN> | <nome ou "não aceito"> |

## Conhecimento durável produzido (OBRIGATÓRIA)

> O que sai do rastro da execução e entra no repositório permanentemente.
> "nenhum" é resposta válida — e comum.

- Decisões registradas: DEC-<NNN> ou "nenhuma"
- Padrões adicionados a `.ai/context/`: `<arquivo>` ou "nenhum"
- Regras adicionadas ao `AGENTS.md`: <descrição> ou "nenhuma"

## Retenção aplicada (OBRIGATÓRIA)

- Estratégia: <delete_transient_artifacts | archive_closeout_only | keep_active>
- Artefatos transitórios removidos: <sim | não>
- Registro de auditoria: `<caminho do -audit.json>`

## Status final (OBRIGATÓRIA)

<closed | closed_with_required_follow_up_tracked | blocked_by_required_follow_up>
