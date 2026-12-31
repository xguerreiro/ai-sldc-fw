---
skill: "pr-strategy"
use_when: "Level 4 e 5, depois do fatiamento e ANTES da primeira implementação. A entrega tem mais de um PR, ou tem um PR cuja ordem de merge depende de algo."
loads: [".ai/templates/planning.md#PRs planejados e ordem de merge", ".ai/templates/planning.md#Compatibilidade entre PRs", ".ai/templates/planning.md#Dependência externa", ".ai/deliveries/<delivery-id>/planning.md"]
avoid_loading: ["o diff", "relatórios de implementação", "código fonte", ".ai/examples/"]
---

# Skill: estratégia de PRs

## Objetivo

Decidir **quais PRs existem, o que torna cada um revisável sozinho, e em que ordem eles
mergeiam — com o motivo da ordem**.

A frase que organiza a skill, e ela é uma instrução: **o PR existe para que a revisão seja
possível, não para organizar o trabalho do autor.** A unidade de divisão é a **atenção de
quem revisa**, não a conveniência de quem escreve.

A instância se chama **`pr-strategy.md`** e vive em
`.ai/deliveries/<delivery-id>/planning.md`.

## Entrada mínima

- O **mapa da entrega**, com as fases e as tasks de cada uma.
- A **tabela de fatias**, com os arquivos permitidos de cada task.
- O **contract-check**, quando existir — é ele que diz se há borda pública no caminho, e
  borda pública decide ordem de merge.

## Protocolo

1. **Para cada PR, escreva em UMA frase o que o torna revisável sozinho.** Esta é a coluna
   que decide se o PR deve existir: quem revisa precisa poder julgar o PR **sem** abrir os
   outros.

   **Se a justificativa de um PR é "ficou grande", a resposta é FATIAR A TASK, não criar
   PR.** PR criado para dividir um diff grande divide o diff e não divide a mudança: o
   revisor continua precisando dos dois para entender qualquer um.
2. **Declare a ordem de merge, e o MOTIVO de cada precedência.** "PR-002 depois de PR-001
   porque depende" não é motivo: `dependência` exige dizer **qual**. Nomeie o elemento — a
   função que o segundo chama, a coluna que ele lê, o evento que o primeiro passa a publicar.
3. **Responda se o repositório fica funcional ENTRE os merges**, e não só no fim. As duas
   respostas são legítimas, e a segunda só vale com a janela declarada:
   - `sim, porque …` — nomeando o mecanismo (caminho desligado, campo opcional, feature
     flag);
   - `não, e a janela é …` — nomeando o intervalo e o que fica quebrado nele.

   **Ficar em silêncio aqui é afirmar a primeira sem o mecanismo.** Entre dois merges existe
   um estado do repositório que ninguém planejou, e é nele que o deploy acontece.
4. **Declare o mecanismo de desligamento**, quando houver: feature flag, config, caminho
   não alcançado. Não havendo, escreva `não aplicável` — e saiba que isso torna a ordem de
   merge a **única** proteção.
5. **Declare a dependência externa** quando algum PR depender de outra entrega, de um deploy
   ou de uma migração, classificando-a em `bloqueante` ou `preferencial`. Não havendo,
   **delete a seção**.
6. **Declare os PRs em `prs{}` no estado**, com `tasks`, `merge_order_position` e
   `human_review_required: true` — que é o default e não é dispensável por conveniência.
7. **Grave `planning.pr_strategy_done = true`** depois de o artefato existir em disco e
   passar o lint.

## Saída esperada

- `.ai/deliveries/<delivery-id>/planning.md`, no formato de
  `.ai/templates/planning.md`, com a seção de dependência externa **preenchida ou
  deletada**;
- `prs{}` no estado com um item por PR planejado, em `status: planned`;
- `planning.pr_strategy_done = true`.

## Limites

- **Escreve UMA seção de um arquivo COMPARTILHADO.** `planning.md` é escrito por cinco
  skills, cada uma no seu bloco: leia o arquivo inteiro, insira ou substitua as seções
  deste bloco e **preserve o resto byte a byte**. Reescrevê-lo a partir do template apaga o
  trabalho de quem veio antes, e apaga em silêncio. A regra inteira, com o limite
  declarado, está no cabeçalho de `.ai/templates/planning.md`.
- **Não prepara PR e não escreve descrição.** Isso é `.ai/skills/pr-preparation.md`, e
  acontece quando as tasks do PR estão em `done`. A estratégia é **planejamento**; a
  descrição é **relato do que foi feito**.
- **Não revisa.** Nem o diff, nem a descrição.
- **Não escreve `ai_review_mode` nem `independence_evidence`.** Quem planeja o PR não
  declara como ele foi revisado.
- **Não decide merge.** A ordem de merge é um plano; o merge é o **Gate 3**, decisão humana
  registrada (`.ai/agent/human-gates.md`).
- **`merge_order_position` não tem regra que o leia.** Preenchê-lo não satisfaz
  gate nenhum, e está declarado em `.ai/templates/delivery-state.md`. O que a ordem protege,
  ela protege por disciplina de quem conduz os merges — não por trava.
- **Não reabre o fatiamento por conta própria.** Concluir que uma task deveria ser duas é um
  achado legítimo desta skill, e ele volta para `.ai/skills/task-slicing.md` em vez de ser
  resolvido aqui com um PR a mais.
