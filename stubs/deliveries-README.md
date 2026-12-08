# Entregas

Aqui vivem os artefatos de entrega deste repositório: um diretório por entrega, nomeado
pelo seu id (`FEATURE-NNN`), contendo o estado da entrega e os artefatos que ela produziu.

Uma entrega Level 5 completa, com uma task e um PR, tem **nove** arquivos aqui:
`delivery-state.json`, `intake.md`, `planning.md`, `safety.md`, `approvals.md`,
`task-card-<TASK-NNN>.md`, `implementation-report-<TASK-NNN>.md`,
`review-record-<PR-NNN>.md` e `closeout.md`. Uma Level 2 tem três. **O nível decide quais
seções de cada arquivo existem**, e seção que não se aplica é deletada — ver
`.ai/agent/level-policy.md` e `.ai/skills/artifact-selection.md`.

Entrega criada antes da `v2.0.0` tem os nomes antigos (`spec.md`, `risk-review.md`,
`human-checkpoint-CHK-001.md`, …) e **continua funcionando**: o lint a verifica com as
mesmas regras e avisa nomeando o arquivo de destino. Para converter, rode
`python3 .ai/lint/migrate-artifacts.py` (sem `--apply`, ele só relata).

Este diretório é de classe **REPOSITÓRIO**: o instalador do framework o cria uma vez e
nunca mais o toca.

`_archive/` é arquivo morto — entrega encerrada que se guarda por auditoria. Por
convenção, **diretório com prefixo `_` não é entrega** e é ignorado pelas regras de entrega
ativa e pelo guard do instalador.

**Mas ele NÃO é ignorado por todo mundo**, e a distinção importa. Três regras têm varredura
própria sobre ele — `audit-record-schema`, `audit-no-person` e `metrics-source-required` —,
e a camada 3 de `.ai/metrics/verify.sh` afere a **imutabilidade** de cada
`_archive/<delivery-id>-audit.json`: registro com `closed_at` preenchido não é reescrito, e
correção de métrica é **evento novo** no arquivo.

**O que entra aqui no fechamento:** o registro de auditoria (`<id>-audit.json`, dado
estruturado para quem verifica) e o `closeout.md` (documento para quem lê). O que **sai** do
diretório da entrega é o transitório — estado, task cards, relatórios, reviews
intermediárias —, e **só depois** de o registro existir: a ordem é guard
(`retention-order`), porque a remoção é irreversível e o registro é a única coisa que
sobrevive a ela.

**Uma intenção só lê este diretório:** "gerar relatório de métricas"
(`.ai/commands/metrics-report.md`). Fora dela, o arquivo morto é ruído caro — ver
`.ai/agent/context-loading-policy.md`.
