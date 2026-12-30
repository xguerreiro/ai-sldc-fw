# Registro de revisão — PR-<NNN>

> **Nome do arquivo da instância: `review-record-PR-NNN.md`**, dentro de
> `.ai/deliveries/<delivery-id>/` — por exemplo `review-record-PR-001.md`.
> O nome é contrato, não preferência: o verificador encontra este artefato por padrão de
> nome, e encontra cada parte dele **por seção**. Instância fora do padrão existe em disco e
> é **invisível ao lint** — artefato presente e governança ausente.
>
> **Um PR, um arquivo.** Entrega com três PRs tem três registros, e isso é deliberado: o
> que cada PR garante, o que a triagem achou nele e o que o humano decidiu sobre ele são o
> mesmo assunto. O que **não** é o mesmo assunto é PR com PR.
>
> **AS TRÊS PARTES DESTE ARQUIVO NÃO SE SUBSTITUEM, e a diferença é o contrato.**
> **AI Review é triagem; PR Review é análise do diff; Human Review decide merge.** Nenhum
> valor de `Recomendação` e nenhum valor de `Decisão` aprova merge — quem aprova merge é o
> **Gate 3**, registrado em `approvals.md` e lido do `human_checkpoints{}` do
> `delivery-state.json` pelo guard `WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED`. Agente não
> aprova o próprio PR, e revisão feita pelo mesmo agente que escreveu o diff não é revisão:
> é releitura.
>
> Seção `(OPCIONAL)` não aplicável é **deletada**, nunca preenchida com `N/A`.
>
> **Esta nota de uso, e toda nota em citação (`>`) deste arquivo, é deletada no artefato
> preenchido.**
>
> **Este arquivo consolida o que até a `v1.1.0` eram três:** `pr-description-PR-NNN.md`,
> `ai-review-PR-NNN.md` e `pr-review-PR-NNN.md`. A substituição e o motivo estão em
> `docs/decisions/DEC-010-consolidacao-de-artefatos-de-entrega.md` no repositório do
> framework.

## O que muda (OBRIGATÓRIA)

<uma frase. Não é o changelog do diff.>

## Tasks incluídas (OBRIGATÓRIA)

- TASK-<NNN> — `<linha de ## Fatias em planning.md ou intake.md>`

## Requisitos atendidos (OPCIONAL — obrigatória em Level 3 ou acima)

- REQ-<NNN>

## O que este PR garante (OBRIGATÓRIA)

- <garantia verificável>

## O que este PR NÃO garante (OBRIGATÓRIA)

> Vazia é reprovação. Todo PR deixa algo de fora.

- <limite explícito>

## Breaking change (OBRIGATÓRIA)

> "nenhum" só vale com menção aos consumidores verificados.

- Classificação: <nenhum | sim>
- Consumidores verificados: <lista, ou referência à tabela de consumers de `planning.md`>

## Garantias operacionais (OPCIONAL — obrigatória se a mudança toca scheduler, fila, migração ou integração externa)

- Idempotência: <como está garantida>
- Reprocessamento: <o que acontece ao reexecutar>
- Rollback: <referência às seções de rollback de `safety.md`>

## Como verificar (OBRIGATÓRIA)

```bash
<comandos executáveis. Não "rodar os testes".>
```

## Checklist (OBRIGATÓRIA)

- [ ] diff dentro dos arquivos permitidos da task
- [ ] critérios de aceite cobertos por teste
- [ ] orçamento de diff respeitado ou excesso justificado
- [ ] contrato conferido contra o bloco de contrato de `planning.md`
- [ ] achados incidentais registrados, não corrigidos aqui

## Modo de revisão (OBRIGATÓRIA)

> Abre a parte de **triagem automática**. Daqui até `Recomendação`, quem escreve é o
> revisor isolado — e ele não decide nada.
>
> `independent` é sub-agente novo, que recebe só o prompt fixo abaixo. `self_reviewed` é modo
> DEGRADADO: mesma sessão que implementou, permitido quando não há mecanismo de sub-agente,
> e sempre declarado. `independent` SEM âncora não distingue independência de afirmação.

- Modo: <independent | self_reviewed>
- Âncora de independência: <id de sub-agente | link de run | timestamp de sessão distinta>

## Prompt do revisor (OBRIGATÓRIA)

> Cole o bloco de `.ai/skills/ai-review.md` (`Prompt fixo do revisor`) palavra por palavra,
> com as três vagas preenchidas, e nada mais: nenhum resumo do autor. O lint confere cada
> trecho fixo (`ai-review-fixed-prompt`). Uma revisão por PR: uma segunda seção de prompt é
> segunda revisão, e é achado.

```text
<o prompt fixo, com o pedido literal, o caminho do plano e o comando do diff>
```

## Achados confirmados (OBRIGATÓRIA)

> Só é achado o que uma sonda descartável confirmou: um comando, um teste ou um script que o
> revisor rodou, e que não fica no repositório. Sem achado, escreva `nenhum` no lugar da
> tabela.

| Achado | Sonda | Resultado |
|---|---|---|
| <defeito em uma frase> | `<comando rodado>` | <o que a sonda mostrou> |

## Notas (OBRIGATÓRIA)

> O que o revisor suspeita e não confirmou. Nota não bloqueia e não pede correção. `nenhuma`
> é resposta válida.

- <suspeita>

## Passada de correção (OBRIGATÓRIA)

> Uma passada, sobre os achados confirmados, e **nenhuma segunda revisão**. `nenhuma` quando
> não houve achado.

- <achado> — <o que foi corrigido, e o commit>

## Recomendação (OBRIGATÓRIA)

> UM único valor do enum. **Nenhum destes valores aprova merge:** `ok_for_human_review` diz
> que a triagem terminou, não que a mudança é aceitável.

<ok_for_human_review | request_changes | needs_human_judgment>

## Escopo revisado (OBRIGATÓRIA)

> Abre a parte de **análise humana do diff**. Daqui até `Decisão`, quem escreve é o PR
> Review, que olha o diff concreto contra task, contrato e padrões.

- Arquivos permitidos pela task: <n>
- Arquivos tocados pelo diff: <n>
- Fora dos permitidos: <lista ou "nenhum">

## Aderência aos critérios de aceite (OBRIGATÓRIA)

| Critério | Atendido | Evidência no diff |
|---|---|---|
| <referência> | <sim \| não \| parcial> | `<arquivo:linha>` |

## Contrato (OPCIONAL — obrigatória se a entrega tem bloco de contrato em `planning.md`)

- Divergência em relação ao bloco de contrato: <nenhuma ou descrição>

## Testes (OBRIGATÓRIA)

- Existem testes para os critérios: <sim | não>
- Cobrem o caminho de falha: <sim | não | não aplicável>

## Aderência ao orçamento de diff (OBRIGATÓRIA)

> O título desta seção difere do `Orçamento de diff` da triagem **de propósito**, e o
> motivo é mecânico: o verificador encontra seção por título normalizado e devolve a
> **primeira** que casa. Dois títulos iguais no mesmo arquivo fariam a regra da triagem ler
> a seção da revisão humana, ou o inverso, em silêncio — a trava que existe em dois lugares
> e concorda em nenhum.

- Esperado: <n> · Real: <n> · Excesso justificado: <sim | não | não aplicável>

## Riscos não tratados (OBRIGATÓRIA)

- <risco> — <impacto em 1 linha> · ou "nenhum"

## Achados (OBRIGATÓRIA)

| Severidade | Achado | Arquivo |
|---|---|---|
| <bloqueante \| relevante \| menor> | <descrição> | `<arquivo:linha>` |

## Decisão (OBRIGATÓRIA)

> UM único valor do enum. Dois valores na linha é reprovação.
> **Nenhum destes valores é o merge:** o merge é o Gate 3, em `approvals.md`.

<approve | approve_with_notes | approve_with_required_follow_up | request_changes | needs_human_judgment>
