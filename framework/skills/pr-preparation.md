---
skill: "pr-preparation"
use_when: "Quando todas as tasks de um PR estão em done e a entrega vai de PREPARING_PR para REVIEWING_PR: montar a descrição revisável do PR a partir das tasks, dos relatórios e do contract check."
loads: [".ai/templates/review-record.md", "as linhas de fatia das tasks incluídas", "as seções Verificação das tasks incluídas, no planning.md", ".ai/deliveries/<delivery-id>/planning.md — só se a entrega tiver um"]
avoid_loading: ["o código fonte", ".ai/examples/", "docs/", "entregas que não são a ativa", "os relatórios de tasks que NÃO entram neste PR"]
---

# Skill: pr preparation

## Objetivo

Montar a **descrição revisável** do PR: o que muda, quais tasks entram, o que o PR garante,
o que ele **não** garante, e como verificar.

A instância se chama **`review-record-PR-NNN.md`** e vive em
`.ai/deliveries/<delivery-id>/pr-description-PR-NNN.md`. O nome é **contrato**: o
verificador encontra este artefato por prefixo, e instância fora do padrão existe em disco
e é **invisível ao lint** — artefato presente com governança ausente.

O estado do PR mora em `prs{}`, no `delivery-state.json`.

## Esta skill NÃO revisa

Ela **monta**. Quem compara o diff com a task é `.ai/skills/pr-review.md`; quem faz triagem
ampla é `.ai/skills/ai-review.md`; quem decide o merge é o humano, no Gate 3.

Misturar as duas primeiras no mesmo passo é como a revisão passa a herdar as premissas de
quem preparou o PR — inclusive as erradas. Preparar e revisar são **modos** diferentes
(`.ai/agent/operating-modes.md`), e a troca é dita em voz alta.

## Entrada mínima

- As tasks que entram neste PR, pelos ids, com `status: done` no estado.
- As seções `Verificação — <TASK>` dessas tasks — é de lá que vêm as contagens de diff
  e as evidências de critério, **medidas**, nunca estimadas.
- O `contract-check.md` da entrega, quando houver: é dele que sai a classificação de
  compatibilidade e a lista de consumidores encontrados por busca executada.
- O `verification_baseline{}` do estado, para a seção "Como verificar".

## Protocolo

1. **Declare o PR no estado.** Crie a entrada `PR-NNN` em `prs{}` com `title`, `tasks`
   (a lista de ids), `status: "planned"` e `human_review_required: true` — que é o
   **default**: o Gate 3 é obrigatório **sempre**, antes de merge
   (`.ai/agent/human-gates.md`).
2. **Monte a descrição** a partir de `.ai/templates/review-record.md`. Perfil
   proporcional: em Level 1/2 as seções de requisitos e de garantias operacionais
   normalmente são **deletadas** — seção opcional não aplicável é deletada, nunca
   preenchida com `N/A`.
3. **Preencha "O que este PR NÃO garante".** Vazia é **reprovação**, e isso é regra
   executada (`pr-not-guarantees-filled`). Todo PR deixa algo de fora; o que não foi
   declarado como fora de garantia é lido como **garantido**.
4. **Declare o breaking change.** `nenhum` **só vale** com menção aos consumidores
   verificados — a lista, ou a referência à tabela do contract-check, que é onde a busca
   executada mora. "Não quebra nada" é afirmação forte, e o que a sustenta é a lista de
   quem consome.
5. **Escreva "Como verificar" com comandos executáveis.** Não "rodar os testes": o comando
   que roda, copiável, o mesmo que o baseline usou.
6. **Transicione** `PREPARING_PR -> REVIEWING_PR` só quando o guard permitir
   (`.ai/agent/state-machine.md`): descrição em disco e **todas** as tasks do PR em `done`.

## Saída esperada

- `.ai/deliveries/<delivery-id>/pr-description-PR-NNN.md`, no formato do template, com as
  seções opcionais não aplicáveis **deletadas**;
- a entrada `PR-NNN` em `prs{}` com `title`, `tasks`, `status` e `human_review_required`;
- a transição registrada em `transitions`, quando o guard permitir;
- o relato ao humano do que entrou no PR e do que ficou fora dele.

## Limites

- **Não revisa o próprio PR.** Nem "para adiantar", nem "porque já li o diff".
- **Não inventa número.** Contagem de arquivos, exit code e nome de teste vêm do
  seção `Verificação`, que os **mediu**. Métrica estimada é fabricação.
- **Não amplia o PR.** Task que não está na lista não entra porque "já estava pronta":
  cada PR é pequeno e coeso, e `tasks` é a fronteira declarada.
- **Não declara `human_review_required: false`** por conveniência. O campo é booleano com
  default `true`, e o Gate 3 é obrigatório sempre, antes de merge.
- **Não escreve `ai_review_mode` nem `independence_evidence`.** Esses dois campos são
  escritos por `.ai/skills/ai-review.md`, e **só** por ela — quem prepara o PR não declara
  como ele foi revisado.
