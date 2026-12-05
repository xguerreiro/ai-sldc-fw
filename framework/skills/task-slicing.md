---
skill: "task-slicing"
use_when: "Depois da spec e, havendo contrato, depois do contract check. É a skill que fecha o planejamento de uma entrega Level 3 e produz os cards que a implementação consome."
loads: [".ai/templates/task-card.md", ".ai/agent/level-policy.md", ".ai/templates/delivery-state.md"]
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
2. **Para cada task, escreva o card** em `.ai/deliveries/<delivery-id>/task-card-TASK-NNN.md`,
   no formato de `.ai/templates/task-card.md`, com:
   - **objetivo em uma frase** — precisando de duas, a task está grande;
   - **arquivos permitidos**: lista **fechada**, derivada do contract check e do discovery.
     Sem curinga, sem `etc`, sem "e correlatos". Arquivo que não está na lista não é
     tocado; precisando ser, a task **para** e pede autorização, ou se quebra;
   - **`requirements`**: os `REQ-NNN` da spec que esta task atende. Em Level 3 e acima,
     task com Definition of Ready `done` e `requirements` vazio é achado — task sem
     requisito é task que ninguém pediu;
   - **critérios de aceite testáveis**, cada um com a forma observável declarada;
   - **comando de verificação executável e copiável**, em bloco de código. Prosa descrevendo
     a verificação não é comando;
   - **orçamento de diff** pela tabela única de `.ai/agent/level-policy.md` — este card
     **não** repete os números da tabela, referencia;
   - **`blocked_by`**: as tasks que precisam estar `done` antes desta começar;
   - **checklist de Definition of Ready** em itens `- [ ]`, e **em nenhum outro marcador**:
     existe uma regra que cruza o `definition_of_ready` do estado com os itens
     **desmarcados** do card, e outro marcador de caixa quebra o cruzamento.
3. **Garanta que tasks paralelas tenham arquivos permitidos DISJUNTOS** e **nenhuma
   dependência entre si**. Duas tasks são paralelas quando nenhuma aparece no `blocked_by`
   da outra, direta ou transitivamente. Interseção de arquivos entre tasks paralelas é
   conflito de merge agendado: ou declare a dependência, ou mova o arquivo para uma das
   duas.
4. **Confira o orçamento de diff de cada task** contra a tabela do nível. Estouro previsto
   aqui é sinal de **quebra**, não de justificativa: volte ao passo 1.
5. **Inclua, obrigatoriamente, o item `- [ ] checkpoints obrigatórios aprovados`** no
   checklist de Definition of Ready de toda task. Quem o marca é
   `.ai/skills/human-checkpoint.md`, **depois** de todo checkpoint obrigatório da entrega
   estar `approved` — e nunca o fatiamento, que é quem escreve o card.
   **Não remova o item** e não o marque "porque o resto está pronto": item removido é gate
   que desaparece do artefato, e marcá-lo sem a aprovação é o avaliado assinando pelo
   avaliador.
6. **Registre cada task no estado da entrega**: `tasks.<TASK-NNN>` com `title`, `status`,
   `blocked_by`, `definition_of_ready`, `requirements` e o orçamento previsto.
   `definition_of_ready` só vai para `done` quando **todo** item do checklist do card
   estiver marcado — e, enquanto houver checkpoint obrigatório não aprovado na entrega, o
   item correspondente fica desmarcado e ele **não** vai.
7. **Em Level 4 e 5 com mais de um responsável, grave `tasks.<TASK>.task_issue`** com a
   issue que representa a task — e **o claim é o assignee dessa issue**, nunca um nome
   escrito em arquivo. Nome em arquivo é claim que duas sessões gravam ao mesmo tempo sem
   conflito de merge visível; assignee de issue é estado que mora fora do repositório e tem
   um dono só.

   O esquema é **tudo ou nada**: declarar `task_issue` em uma task e deixar as outras sem o
   campo é achado de `task-issue-multidev` — task cujo claim não mora em lugar nenhum.

8. **Grave `artifacts.task_slicing = done`** depois de os cards existirem em disco e
   passarem o lint.

## Saída esperada

- um `task-card-TASK-NNN.md` por task, em disco, passando o lint;
- `tasks.*` preenchido no estado da entrega, com `requirements` apontando `REQ` que existem
  na spec;
- `artifacts.task_slicing = done`;
- o relato da divisão: quantas tasks, quais são paralelas, qual é a ordem imposta por
  `blocked_by`, e qual é a primeira task pronta.

## Limites

- **Não implementa.** Fatiar e codar na mesma passada é como a lista de arquivos permitidos
  deixa de ser fechada.
- **Não justifica estouro de orçamento para evitar quebrar a task.** A justificativa é para
  o irredutível, e o irredutível nomeia por que não se divide.
- **Não redeclara o orçamento de diff**: referencia `.ai/agent/level-policy.md`.
- **Não marca `definition_of_ready = done` sobre checklist que não preencheu.** Esse é o
  movimento exato do avaliado editando o critério de avaliação, e é o que a regra de
  cruzamento com o card existe para pegar.
- **Não cria task sem requisito** para "cobrir o resto". Task sem `REQ` em Level 3 é escopo
  entrando pela porta de serviço.
