# Mapa da entrega — FEATURE-001

## Fases

| Fase | Entrega observável | Tasks | Depende de |
|---|---|---|---|
| scheduler | o disparo acontece no horario agendado, sem duplicidade | TASK-001 | nenhuma |

## Tasks paralelas

| Grupo | Tasks | Arquivos disjuntos conferidos |
|---|---|---|
| nenhum | TASK-001 | sim |

## Checkpoints

| Checkpoint | Gate | Antes de qual fase | Obrigatório |
|---|---|---|---|
| CHK-001 | 2 | scheduler | true |

## Estratégia de verificação

- Por task: `python3 -m pytest tests -q`
- Da entrega inteira: `python3 -m pytest tests -q`
- Baseline capturado em: ver verification_baseline no estado

## Critério de conclusão

- o ciclo roda por sete dias sem duplicidade, medido pelo contador de disparo por campanha

## Riscos da entrega

| Risco | Fase afetada | Mitigação |
|---|---|---|
| RISK-001 | scheduler | claim de idempotencia gravado antes do efeito |
| RISK-002 | scheduler | perda de disparo numa janela, declarada e aceita no design |
