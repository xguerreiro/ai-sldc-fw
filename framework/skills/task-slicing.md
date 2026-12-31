---
skill: "task-slicing"
use_when: "Depois da spec e, havendo contrato, depois do contract check. É a skill que fecha o planejamento e escreve a tabela de fatias que a implementação consome."
loads: [".ai/templates/planning.md — a seção Fatias (Level 3+)", ".ai/templates/intake.md — a seção Fatias (Level 2)", ".ai/agent/level-policy.md — completo só na carga completa do núcleo", ".ai/templates/delivery-state.md"]
avoid_loading: ["código fonte além dos arquivos listados pelo discovery", ".ai/examples/", "docs/", "relatórios de tasks já concluídas"]
---

# Skill: task slicing

## Objetivo

Quebrar a entrega em tasks **pequenas, prontas e verificáveis**, cada uma com fronteira
declarada e comando de verificação executável.

A regra que organiza tudo o que vem abaixo:

> **Feature grande não vira task grande.**

Task que excede o orçamento de diff do nível é **quebrada antes de nascer**, não
justificada depois. A justificativa de estouro existe para o caso irredutível — renomeação
mecânica que atravessa chamadores, por exemplo — e não para a task que ninguém se dispôs a
dividir. Estourar o orçamento na hora de fatiar é escolher o PR que ninguém revisa.

## Entrada mínima

- A spec da entrega, com os `REQ-NNN` e os critérios de aceite.
- O contract check, quando a entrega toca contrato: dele vem a lista de arquivos que a
  mudança realmente atinge.
- A saída do discovery: caminhos reais e comando de verificação **do repositório**, o que
  está no `AGENTS.md` e não um comando inventado na hora.
- O nível da classificação, para o orçamento de diff.

## Protocolo

1. **Agrupe os requisitos por fronteira de arquivo**, não por tema. Duas tasks que tocam o
   mesmo arquivo não são duas tasks: são uma task com duas descrições, e elas vão colidir
   na integração.
2. **Para cada task, escreva uma linha na tabela `## Fatias`** — no `planning.md` a partir
   do Level 3, no `intake.md` no Level 2 —, com:
   - **objetivo em uma frase** — precisando de duas, a task está grande;
   - **REQ**: os `REQ-NNN` da spec que esta task atende (`—` no Level 2, que não tem spec);
   - **arquivos permitidos**: caminhos entre crases, lista **fechada**, derivada do contract
     check e do discovery. Sem curinga, sem `etc`, sem "e correlatos". Arquivo que não está
     na lista não é tocado; precisando ser, a task **para** e pede autorização, ou se quebra;
   - **fora de escopo**: o que a task não toca, em prosa curta. Nunca vazio;
   - **verificação**: o comando entre crases, executável e copiável. Prosa descrevendo a
     verificação não é comando;
   - **depende de**: as tasks que precisam estar `done` antes desta, ou `—`.

   A linha **completa** é a Definition of Ready. Critérios de aceite ficam na spec e o
   orçamento de diff fica em `.ai/agent/level-policy.md`: a linha não os repete.
3. **Garanta que tasks paralelas tenham arquivos permitidos DISJUNTOS.** Duas tasks são
   paralelas quando nenhuma aparece no "depende de" da outra, direta ou
   transitivamente. Interseção de arquivos entre tasks paralelas é conflito de merge
   agendado: ou declare a dependência, ou mova o arquivo para uma das duas.
4. **Confira o orçamento de diff de cada task** contra a tabela do nível. Estouro previsto
   aqui é sinal de **quebra**, não de justificativa: volte ao passo 1.
5. **Não reabra os checkpoints.** A entrada em `TASKING` já exige todo checkpoint
   obrigatório aprovado (`.ai/agent/state-machine.md`); o fatiamento não os marca nem os
   declara.
6. **Registre cada task no estado da entrega**: `tasks.<TASK-NNN>` com o `status`, e só.
   Objetivo, REQ e dependência moram na linha; repeti-los no estado criaria duas cópias que
   discordam em silêncio. O `status` vai para `ready` só quando a linha da task estiver
   completa.
7. **Em Level 4 e 5 com mais de um responsável, grave `tasks.<TASK>.task_issue`** com a
   issue que representa a task — e **o claim é o assignee dessa issue**, nunca um nome
   escrito em arquivo. Nome em arquivo é claim que duas sessões gravam ao mesmo tempo sem
   conflito de merge visível; assignee de issue é estado que mora fora do repositório e tem
   um dono só.

   O esquema é **tudo ou nada**: declarar `task_issue` em uma task e deixar as outras sem o
   campo é achado de `task-issue-multidev` — task cujo claim não mora em lugar nenhum.

8. **Grave `artifacts.task_slicing = done`** depois de a tabela existir em disco e passar o
   lint.

## Saída esperada

- uma linha por task na tabela `## Fatias`, em disco, passando o lint;
- `tasks.*` no estado da entrega, com o `status` de cada task, e a coluna `REQ` de cada
  linha apontando `REQ` que existem na spec;
- `artifacts.task_slicing = done`;
- o relato da divisão: quantas tasks, quais são paralelas, qual é a ordem imposta pela
  coluna "depende de", e qual é a primeira task pronta.

## Limites

- **Não implementa.** Fatiar e codar na mesma passada é como a lista de arquivos permitidos
  deixa de ser fechada.
- **Não justifica estouro de orçamento para evitar quebrar a task.** A justificativa é para
  o irredutível, e o irredutível nomeia por que não se divide.
- **Não redeclara o orçamento de diff**: referencia `.ai/agent/level-policy.md`.
- **Não marca a task como `ready` sobre linha incompleta.** Task pronta sem linha é o que
  `slice-row-exists` acusa.
- **Não cria task sem requisito** para "cobrir o resto". Task sem `REQ` em Level 3 é escopo
  entrando pela porta de serviço.
