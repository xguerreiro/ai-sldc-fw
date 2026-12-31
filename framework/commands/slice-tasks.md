# slice-tasks — fatiar a entrega em tasks prontas

> Documentação de superfície para o humano. A lógica está em
> `.ai/agent/delivery-router.md` e nas skills que ele carrega; este arquivo não decide nada.

## Quando usar

Depois de a spec existir (e, havendo contrato, depois do contract check), quando você quer a
entrega dividida em tasks pequenas com fronteira declarada — cada uma pronta para ser
implementada sem reabrir o planejamento.

## Exemplo de uso em linguagem natural

```text
Fatie a FEATURE-001 em tasks.
```

```text
Divide isso em tasks pequenas, cada uma com os arquivos que pode tocar.
```

O atalho `fatiar tasks` existe e é equivalente.

## Comportamento esperado

- Aplica `.ai/skills/task-slicing.md` e escreve uma linha por task na tabela `## Fatias` —
  do `planning.md` a partir do Level 3, do `intake.md` no Level 2.
- Cada linha traz: objetivo em **uma** frase, os `REQ-NNN` atendidos, **arquivos
  permitidos** em lista fechada (sem curinga e sem "etc."), fora de escopo, **comando de
  verificação executável** e as dependências. A linha completa é a Definition of Ready.
- **Tasks paralelas têm arquivos permitidos disjuntos.** Interseção entre tasks sem
  dependência declarada é conflito de merge agendado, e é reportada.
- Registra cada task no estado da entrega só com o `status`. A coluna `REQ` da linha aponta
  `REQ` que **existem na spec**, e é o único lugar desse vínculo.
- **Não implementa.** A primeira task pronta é nomeada no fim; executá-la é outra passada
  pela rota.

## Checkpoints

O fatiamento não marca nem declara checkpoint: a entrada em `TASKING` já exige todo
checkpoint obrigatório `approved` (`.ai/agent/state-machine.md`).
