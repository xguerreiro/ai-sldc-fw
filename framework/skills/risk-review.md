---
skill: "risk-review"
use_when: "Level 5 sempre; e em qualquer nível com segurança, auth, dado sensível, pagamento, compliance, migração produtiva ou concorrência crítica. Roda ANTES da aprovação humana e ANTES de qualquer implementação."
loads: [".ai/templates/safety.md", ".ai/deliveries/<delivery-id>/planning.md", ".ai/deliveries/<delivery-id>/planning.md", ".ai/agent/human-gates.md#Gate 2 — Decisão técnica"]

avoid_loading: ["o diff", "relatórios de implementação", "a opinião de outra revisão", ".ai/examples/"]
---

# Skill: revisão de risco

## Objetivo

Percorrer a superfície da mudança **antes** de ela existir em código, na ordem que vai do que
entra até o que não volta atrás, e terminar num **veredito**.

O veredito não é recomendação. `não pode seguir` **bloqueia**: a regra
`risk-review-verdict` acusa a entrega que está além de `PLANNING` com esse veredito no
artefato.

A instância se chama **`risk-review.md`** e vive em
`.ai/deliveries/<delivery-id>/safety.md`.

## Entrada mínima

- O **design doc**, que nomeou os componentes afetados e o fluxo, inclusive o caminho de
  falha.
- A **spec**, com os `REQ`.
- O **contract-check**, quando existir.
- Os arquivos de `.ai/context/` dos temas que a mudança toca — em particular autorização,
  dado persistido e concorrência.

**Não recebe o diff**, e o motivo não é preferência: o diff não existe ainda. Esta revisão é
sobre a **superfície descrita**, e é por isso que ela cabe antes do código.

## Protocolo

Percorra o template **na ordem**, que é a ordem do risco — do que entra ao que não volta:

1. **Superfície de ataque.** Uma linha por **entrada**: parâmetro, payload, header, arquivo.
   Para cada uma, a **origem** (externa, interna, outro serviço), se é **confiável**, e a
   **validação** — mecanismo, ou a palavra `ausente`. `ausente` é uma resposta válida e é
   exatamente o tipo de linha que esta seção existe para produzir.
2. **Autorização.** Quem pode executar, **onde a decisão é tomada** (`arquivo:linha`), e a
   pergunta que importa: **é possível executar sem passar por ela?** `sim` aqui não é uma
   observação — é um achado, e entra na seção de achados com severidade.
3. **Dado sensível.** Uma linha por dado: onde trafega, onde repousa, **se aparece em log** e
   **se é mascarado**. Dado sensível em log é a forma mais comum de vazamento que passa por
   todas as revisões de código, porque o log não é a mudança.
4. **Falha e abuso.** Três perguntas, e nenhuma delas é hipotética:
   - o que acontece se **chamarem duas vezes** (idempotência);
   - o que acontece se **pararem no meio** (entidade presa em estado intermediário);
   - o que um **ator malicioso** tentaria primeiro — com a mitigação ao lado.
5. **Reversibilidade.** Se a mudança é reversível, **o que não volta atrás** (dado migrado,
   efeito externo, notificação enviada) e a referência ao plano de rollback. "nada" é
   resposta válida e precisa ser verdade.
6. **Achados**, com severidade (`bloqueante`, `relevante`, `aceito`) e a **ação exigida antes
   de implementar**. Achado `aceito` sem ação é legítimo; achado `bloqueante` sem ação é
   seção não preenchida.
7. **Veredito**, com **um** valor do vocabulário do template:
   - `pode seguir`;
   - `pode seguir com as ações listadas` — e as ações são as da seção de achados;
   - `não pode seguir`.

   Dois valores na linha é reprovação: quem lê não sabe qual deles bloqueia.
8. **Grave `planning.risk_review_done = true`** depois de o artefato existir em disco e
   passar o lint.

## Saída esperada

- `.ai/deliveries/<delivery-id>/safety.md`, no formato de
  `.ai/templates/safety.md`, com todas as seções obrigatórias preenchidas e o veredito
  num único valor;
- `planning.risk_review_done = true`;
- `risks[]` no estado, com um `RISK-NNN` por achado que sobrevive à entrega.

## Limites

- **Escreve UM dos dois blocos de um arquivo COMPARTILHADO.** `safety.md` traz a revisão de
  risco e o plano de rollback, e os dois são independentes: leia o arquivo inteiro, insira
  ou substitua as seções deste bloco e **preserve o resto byte a byte**. A regra inteira,
  com o limite declarado, está no cabeçalho de `.ai/templates/safety.md`.
- **O veredito `não pode seguir` BLOQUEIA; não é recomendação.** A entrega não sai de
  `PLANNING` com ele, e seguir é achado de `risk-review-verdict`. Mudar o veredito para
  destravar é o avaliado editando o critério de avaliação.
- **Não substitui aprovação de segurança humana.** Esta revisão é o **insumo** dela. Em
  Level 5 a aprovação é registrada em checkpoint, com **citação literal e âncora**
  (`l5-approval-anchored`), e quem a concede responde por ela.
- **Não é pentest e não é modelagem de ameaça formal.** É um checklist operacional sobre a
  superfície descrita, e o que ele acha é o que está **escrito** no design — não o que está
  no código.
- **Não implementa a mitigação.** Mitigação declarada aqui vira ação exigida antes de
  implementar, e a implementação é outra passada pela rota.
- **O lint afere FORMA do veredito e a ORDEM em relação ao status da entrega — nunca a
  qualidade da análise.** Uma revisão de risco com as seis seções preenchidas com prosa vazia
  passa. O que reduz isso não é regra: é o cenário de harness que roda um modelo de verdade
  contra o template.
