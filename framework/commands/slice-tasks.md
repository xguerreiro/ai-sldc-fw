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

- Aplica `.ai/skills/task-slicing.md` e escreve um `task-card-TASK-NNN.md` por task em
  `.ai/deliveries/<delivery-id>/`.
- Cada card traz: objetivo em **uma** frase, **arquivos permitidos** em lista fechada (sem
  curinga e sem "etc."), os `REQ-NNN` atendidos, critérios de aceite com forma observável,
  **comando de verificação executável**, orçamento de diff pela tabela única de
  `.ai/agent/level-policy.md`, `blocked_by` e o checklist de Definition of Ready em
  `- [ ]`.
- **Tasks paralelas têm arquivos permitidos disjuntos.** Interseção entre tasks sem
  dependência declarada é conflito de merge agendado, e é reportada.
- Registra cada task no estado da entrega, com `requirements` apontando `REQ` que **existem
  na spec**.
- **Não implementa.** A primeira task pronta é nomeada no fim; executá-la é outra passada
  pela rota.

## O item que só o checkpoint marca

O checklist de Definition of Ready de toda task inclui
`- [ ] checkpoints obrigatórios aprovados`.

**Quem marca esse item é o mecanismo de checkpoint** (`.ai/skills/human-checkpoint.md`),
depois de todo checkpoint obrigatório da entrega estar `approved` — nunca o fatiamento, e
nunca "porque o resto está pronto". Enquanto houver obrigatório não aprovado, o item fica
**desmarcado**, e é por isso que uma entrega com gate aberto não tem task com
`definition_of_ready = done`.

**Não remova o item.** Item removido é gate que desaparece do artefato — e o que desaparece
do artefato não volta sozinho.
