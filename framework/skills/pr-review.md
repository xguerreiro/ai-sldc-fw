---
skill: "pr-review"
use_when: "Quando existe PR preparado e é preciso comparar o DIFF CONCRETO com a task, o contrato, os critérios de aceite e o escopo declarado."
loads: [".ai/templates/review-record.md", ".ai/agent/registry.md#pr_review_decision", "o diff do PR", "a linha de fatia de cada task incluída", ".ai/deliveries/<delivery-id>/planning.md — só se a entrega tiver um"]
avoid_loading: ["docs/", ".ai/examples/", "entregas que não são a ativa", "relatórios de tasks que não entram neste PR"]
---

# Skill: pr review

## Objetivo

Comparar o **diff real** com o que foi combinado: a **task** (o diff faz o que a task
pediu, e só isso?), o **contrato** (a borda pública mudou? quem consome foi considerado?) e
a **estratégia de teste** (o teste está no nível certo e falha quando deveria falhar?).

A instância se chama **`review-record-PR-NNN.md`** e vive em
`.ai/deliveries/<delivery-id>/pr-review-PR-NNN.md`. O nome é contrato, como os demais.

## Entrada mínima — e é mínima mesmo

1. **O diff.** Sem o diff não há revisão de PR: há leitura de descrição, que é outra coisa.
2. **A task vinculada**, pelo card: é de lá que sai a lista de **arquivos permitidos** e os
   critérios de aceite.
3. **O contract-check**, quando a entrega tem um.

## Protocolo

1. **Escopo primeiro.** Conte os arquivos permitidos pela task e os arquivos tocados pelo
   diff, e **nomeie** os que estão fora. Arquivo fora dos permitidos é achado de escopo,
   não detalhe: a fronteira é o que distingue implementação escopada de mudança livre com
   nome de task.
2. **Critério por critério.** Cada critério de aceite ganha uma linha com `sim | não |
   parcial` e a **evidência no diff** — `arquivo:linha`. Critério "atendido por inspeção"
   é critério não atendido.
3. **Contrato.** Havendo contract-check, declare a divergência em relação a ele, ou
   `nenhuma`. Divergência entre o diff e o contract-check aprovado no Gate 1 é o caso mais
   caro: o humano aprovou um contrato e o diff entregou outro.
4. **Testes.** Existem testes para os critérios? Cobrem o **caminho de falha**? Teste que
   só exercita o caminho feliz não distingue código que funciona de código que não roda.
5. **Orçamento de diff.** Esperado contra real, com o excesso justificado ou não
   (`.ai/agent/level-policy.md` é a fonte única dos números).
6. **Riscos não tratados** e **achados**, cada achado com severidade e `arquivo:linha`.
7. **Decida com UM valor do enum** `pr_review_decision` (`.ai/agent/registry.md#pr_review_decision`). Dois

   valores na linha é reprovação, e é regra executada (`enum-pr-review`): quem lê não sabe
   qual dos dois vale.

## Saída esperada

- `.ai/deliveries/<delivery-id>/pr-review-PR-NNN.md`, no formato do template, com as seções
  opcionais não aplicáveis **deletadas**;
- a decisão registrada, com **um** valor do enum;
- quando a decisão é `request_changes`, o estado volta pela aresta que a máquina de estados
  declara — não é o revisor que conserta o diff.

## Limites

- **Não substitui a decisão humana de merge.** É **análise**, não julgamento final de
  risco. O merge é o **Gate 3** (`.ai/agent/human-gates.md`), e é indelegável. Esta skill
  produz a decisão sobre o **diff**; quem responde pelo que entrou é quem aprova o merge.
- **Não conserta o diff.** Achado é reportado; a correção é outra passada pela rota, em
  modo Implementer.
- **Não revisa o que não leu.** Se o diff não está disponível, a revisão **não acontece** —
  e isso é reportado, em vez de substituído por uma leitura da descrição do PR.
- **Não amplia o escopo da revisão para o repositório inteiro.** O alvo é o diff deste PR;
  o que foi notado fora dele é achado incidental, registrado, não corrigido.
- **Não é a AI Review.** A triagem ampla é `.ai/skills/ai-review.md`, e é ela que declara o
  modo e a âncora de independência. As duas são artefatos diferentes, de propósito.
