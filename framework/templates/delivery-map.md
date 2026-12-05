# Mapa da entrega — <entrega>

> Fases, dependências, verificação e critério de conclusão. Não é cronograma.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".

## Fases (OBRIGATÓRIA)

| Fase | Entrega observável | Tasks | Depende de |
|---|---|---|---|
| <nome> | <o que passa a funcionar> | TASK-<NNN> | <fase ou "nenhuma"> |

## Tasks paralelas (OPCIONAL — obrigatória se alguma fase tem mais de uma task simultânea)

> Tasks paralelas têm arquivos permitidos DISJUNTOS e nenhuma dependência entre si.

| Grupo | Tasks | Arquivos disjuntos conferidos |
|---|---|---|
| <nome> | TASK-<NNN>, TASK-<NNN> | <sim \| não> |

## Checkpoints (OBRIGATÓRIA)

| Checkpoint | Gate | Antes de qual fase | Obrigatório |
|---|---|---|---|
| CHK-<NNN> | <1\|2\|3\|4> | <fase> | <true \| false> |

## Estratégia de verificação (OBRIGATÓRIA)

- Por task: <comando>
- Da entrega inteira: <comando>
- Baseline capturado em: <caminho ou "ver verification_baseline no estado">

## Critério de conclusão (OBRIGATÓRIA)

> O que precisa ser verdade para a entrega ser fechável. Verificável, não subjetivo.

- <critério>

## Riscos da entrega (OBRIGATÓRIA)

| Risco | Fase afetada | Mitigação |
|---|---|---|
| RISK-<NNN> | <fase> | <ação> |
