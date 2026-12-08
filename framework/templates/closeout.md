# Closeout — <entrega>

> **Nome do arquivo da instância: `closeout.md`**, dentro de
> `.ai/deliveries/<delivery-id>/`.
> O nome é contrato, não preferência. Instância fora do padrão existe em disco e é
> **invisível ao lint** — artefato presente e governança ausente.
>
> Fecha a entrega. Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".
>
> **Esta nota de uso, e toda nota em citação (`>`) deste arquivo, é deletada no artefato
> preenchido.**
>
> **Este arquivo absorveu o `learning-update.md` da `v1.1.0`** — as seções de
> `Padrão reutilizável` a `Gate 4`, abaixo. A substituição e o motivo estão em
> `docs/decisions/DEC-010-consolidacao-de-artefatos-de-entrega.md` no repositório do
> framework. O que **não** mudou é a divisão que importa: este arquivo **propõe**
> aprendizado; quem escreve em `.ai/context/` e no `AGENTS.md` é
> `.ai/skills/artifact-retention.md`, no passo 2 da retenção, e **somente depois** da
> confirmação do Gate 4.

## Resultado (OBRIGATÓRIA)

- Entrega: FEATURE-<NNN>
- Objetivo original: <1 frase, copiada do bloco de spec de `planning.md`>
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

## Padrão reutilizável (OBRIGATÓRIA)

> Abre o bloco de **aprendizado**, que registra só o que tem valor FUTURO. Ruído aqui custa
> a credibilidade do artefato, e `nenhum` é a resposta mais comum — e legítima.
> Só entra o que se aplica a uma PRÓXIMA entrega. Cada item cita o arquivo que o
> exemplifica.

| Padrão | Evidência | Vai para |
|---|---|---|
| <descrição em 1 frase> | `<caminho:linha>` | `.ai/context/<tema>.md` |

Ou: "nenhum".

## Pitfall (OBRIGATÓRIA)

> O que custou tempo e vai custar de novo se ninguém registrar.

- <descrição> — sinal de que está acontecendo: <sintoma> · ou "nenhum"

## Débito reconhecido proposto (OPCIONAL — obrigatória se a entrega encontrou padrão que não deve ser replicado)

> PROPOSTA: requer confirmação humana. Não confirmado não entra como débito.
> A alternativa tem duas formas, e só duas: caminho de arquivo que **existe** com o padrão
> a seguir no lugar, ou a declaração literal de checkpoint obrigatório. Alternativa que
> aponta para lugar nenhum libera a replicação do padrão que ela acabou de marcar como
> débito, e quem a cobra é `learning-debt-proposal`.

| Padrão | Evidência | Alternativa |
|---|---|---|
| <descrição> | `<caminho>` | `<arquivo que exemplifica o certo>` ou "sem alternativa definida — checkpoint obrigatório" |

## Regra operacional proposta (OPCIONAL — obrigatória se a entrega revelou algo que agentes devem ou não fazer neste repositório)

- <FAÇA ou NÃO FAÇA> — evidência: `<arquivo>`

## Gate 4 (OBRIGATÓRIA)

- Isto deve virar regra do repositório: <sim | não>
- Checkpoint: CHK-<NNN>, registrado em `approvals.md` — ou "não aplicável"

## Conhecimento durável produzido (OBRIGATÓRIA)

> O que sai do rastro da execução e entra no repositório permanentemente.
> "nenhum" é resposta válida — e comum. Os três itens vêm **respondidos**, e quem o cobra é
> `closeout-durable-knowledge`.

- Decisões registradas: DEC-<NNN> ou "nenhuma"
- Padrões adicionados a `.ai/context/`: `<arquivo>` ou "nenhum"
- Regras adicionadas ao `AGENTS.md`: <descrição> ou "nenhuma"

## Retenção aplicada (OBRIGATÓRIA)

> A ordem é guard, não convenção: nada é removido antes de o permanente estar consolidado e
> o registro de auditoria **gravado em disco**. Quem a cobra é `retention-order`.

- Estratégia: <delete_transient_artifacts | archive_closeout_only | keep_active>
- Artefatos transitórios removidos: <sim | não>
- Registro de auditoria: `<caminho do -audit.json>`

## Status final (OBRIGATÓRIA)

<closed | closed_with_required_follow_up_tracked | blocked_by_required_follow_up>
