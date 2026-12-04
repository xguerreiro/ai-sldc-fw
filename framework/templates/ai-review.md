# AI Review — <PR-NNN | TASK-NNN | entrega>

> Triagem ampla e automática. Não substitui PR Review (que olha o diff contra a task)
> nem Human Review (que decide o merge).
> Cada seção abaixo é preenchida com conteúdo OU com a palavra "nenhum". Vazia é reprovação.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca "N/A".

## Modo de revisão (OPCIONAL — obrigatória se Level 4 ou 5)

- Modo: <independent | self_reviewed>
- Âncora de independência: <id de sub-agente | link de run | timestamp de sessão distinta>

> `self_reviewed` é modo DEGRADADO: mesma sessão que implementou. É permitido quando não há
> mecanismo de sub-agente, e é sempre declarado — nunca silencioso.
> `independent` SEM âncora não distingue independência de afirmação.

## Scope creep (OBRIGATÓRIA)

<mudança além do que a task pedia, ou "nenhum">

## Ausência de teste (OBRIGATÓRIA)

<critério sem teste, ou "nenhum">

## Contrato divergente (OBRIGATÓRIA)

<divergência em relação ao contract-check, ou "nenhum">

## Arquitetura violada (OBRIGATÓRIA)

<padrão do repositório contrariado, com evidência, ou "nenhum">

## Edge case (OBRIGATÓRIA)

<caso de borda não tratado, ou "nenhum">

## Orçamento de diff (OBRIGATÓRIA)

<excesso sem justificativa, ou "nenhum">

## Risco operacional (OBRIGATÓRIA)

<duplicidade, entidade presa em estado intermediário, perda de mensagem, ou "nenhum">

## Rollback (OBRIGATÓRIA)

<ausente quando obrigatório, ou "nenhum">

## Descrição × diff (OBRIGATÓRIA)

<inconsistência entre o que o PR diz e o que o diff faz, ou "nenhum">

## Recomendação (OBRIGATÓRIA)

> UM único valor do enum.

<ok_for_human_review | request_changes | needs_human_judgment>
