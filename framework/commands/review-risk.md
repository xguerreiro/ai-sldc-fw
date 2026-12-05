# review-risk — revisar o risco de uma entrega antes do código

> Documentação de superfície para o humano. A lógica está em
> `.ai/skills/risk-review.md`; este arquivo não decide nada.

## Quando usar

**Sempre em Level 5.** E em qualquer nível quando houver **segurança**, **auth**, **dado
sensível**, **pagamento**, **compliance**, **migração produtiva** ou **concorrência
crítica**.

O momento é **antes** da aprovação humana e **antes** de qualquer implementação. Revisão de
risco depois do código não é revisão: é justificativa, e ela chega quando a decisão de
estratégia já foi tomada pelo diff.

## Exemplo de uso em linguagem natural

```text
Revisa o risco do endpoint que expõe o histórico de pagamento do cliente.
```

```text
Antes de implementar: essa migração adiciona coluna NOT NULL com backfill. Qual é o risco?
```

O atalho `revisar risco` existe e é equivalente.

## Comportamento esperado

Percorre `.ai/templates/risk-review.md` **na ordem**, que é a ordem do risco — do que entra
ao que não volta:

- **superfície de ataque**: uma linha por entrada, com origem, confiabilidade e validação
  (`ausente` é resposta válida, e é o tipo de linha que a seção existe para produzir);
- **autorização**: quem pode executar, **onde a decisão é tomada** (`arquivo:linha`) e se é
  possível executar **sem passar por ela** — `sim` aqui é um achado, não uma observação;
- **dado sensível**: onde trafega, onde repousa, **se aparece em log** e se é mascarado;
- **falha e abuso**: chamada dupla, parada no meio, e o que um ator malicioso tentaria
  primeiro;
- **reversibilidade**: o que **não** volta atrás, e a referência ao plano de rollback;
- **achados** com severidade e a **ação exigida antes de implementar**;
- **veredito**, com **um** valor: `pode seguir`, `pode seguir com as ações listadas` ou
  `não pode seguir`.

Grava `planning.risk_review_done = true` e registra os riscos em `risks[]`, com `RISK-NNN`.

**Não recebe o diff** — ele não existe ainda. O que esta revisão avalia é a **superfície
descrita** pelo design, e é por isso que ela cabe antes do código.

## Onde isto para, e como sai de lá

**O veredito `não pode seguir` BLOQUEIA.** Não é recomendação: a entrega não sai de
`PLANNING` com ele, e a regra `risk-review-verdict` acusa a entrega que está além de
`PLANNING` carregando esse veredito no artefato.

A saída dele é **uma**: tratar o que o bloqueou e revisar de novo. Mudar o veredito para
destravar é o avaliado editando o critério de avaliação.

O veredito `pode seguir com as ações listadas` também tem consequência: as ações da seção de
achados são **exigidas antes de implementar**, e um PR que as ignora é PR que seguiu contra
a revisão que ele mesmo citou.

E esta revisão **não substitui a aprovação de segurança humana** — ela é o insumo dela. Em
Level 5 a aprovação é registrada em checkpoint, com **citação literal e âncora externa**
(`l5-approval-anchored`), e quem a concede responde por ela.
