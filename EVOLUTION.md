# EVOLUTION — níveis de mudança e ritual de release

## Níveis de mudança

| Nível | O que toca | Processo |
|---|---|---|
| trivial | typo, clareza de texto | commit direto |
| normal | template, skill, exemplo, lint, stub | PR + gates verdes + entrada no CHANGELOG |
| fundacional | `framework/agent/registry.md`, esquemas de ID, schema do estado, MANIFEST | normal + decision-log + bump **MAIOR** |
| fundacional-aditivo | adição a arquivo da fundação que **não** altera nem remove contrato existente (novo guard, campo opcional com default seguro) | normal + decision-log + bump **MENOR** |

MAIOR = quebra de contrato na fundação · MENOR = aditivo/compatível · PATCH = correção
de texto.

O nível `fundacional-aditivo` **existe desde a origem** do framework, e não como remendo
posterior. Sem ele, acrescentar um guard novo ou um campo opcional com default seguro
custaria bump MAIOR, o que torna o custo de endurecer a fundação indistinguível do custo
de quebrá-la — e o resultado previsível é que ninguém endurece nada.

## Ritual de release

Verificado por executor, não por disciplina:

1. **Gates locais verdes, conferidos pelo exit code.** Nenhum gate deste framework é
   avaliado por inspeção visual de saída.
2. **Toda mudança tem entrada no `CHANGELOG.md`**, classificada: `aditiva | compatível |
   breaking`.
3. **Entrada `breaking` exige incremento do MAIOR** — verificado por check automático.
4. **`LATEST` == topo do `CHANGELOG.md` == tag git anotada** — os três confrontados por
   check automático (check 4 de `framework/lint/validate-source.sh`).
5. **Tag publicada nunca é movida.** Erro gera tag de correção nova.
6. **Toda decisão citada (`DEC-NNN`) tem arquivo em `docs/decisions/`** — verificado.

## Fundação congelada

É de nível `fundacional` — portanto exige decision-log e bump MAIOR para mudar:

- `framework/agent/registry.md`;
- os **esquemas de ID** (`FEATURE-`, `REQ-`, `TASK-`, `PR-`, `CHK-`, `DEC-`, `FU-`,
  `RISK-`), incluindo a regra de não reutilização de `DEC-` e `REQ-`;
- o **schema do estado da entrega**, incluindo a `schema_version` vigente e a regra de
  tolerância;
- o **mapeamento do MANIFEST** (`framework/<p> → .ai/<p>`) e as classes de propriedade
  de arquivo;
- os **nomes dos artefatos e templates**, inclusive o nome do marcador
  `aisldc:managed`.

Adição a qualquer um desses arquivos que não altera nem remove contrato existente é
`fundacional-aditivo`: decision-log sim, bump MENOR.

No framework de origem a fundação foi declarada "congelada" **depois** de já estar
congelada de fato, e cada correção posterior custou bump MAIOR. O congelamento é
declarado aqui, na primeira versão, para que o custo seja conhecido antes de ser pago.

## Defesa primária contra release quebrado

A defesa primária contra release quebrado é o **install-check rodando no consumidor**:
`framework/lint/validate.sh --install-check`, executado pelo `install.sh` ao final de
toda instalação e capaz de reprovar a instalação pelo exit code.

Consequência operacional: **release reprovado na primeira instalação gera tag de
correção**, nunca ajuste manual no repositório filho. Ajuste manual no filho produz
divergência que o próximo `install.sh` apaga sem avisar, e deixa o defeito da release
vivo para todos os outros consumidores.
