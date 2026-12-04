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

Verificado por executor, não por disciplina. Cada passo abaixo **nomeia o seu executor**:
passo sem executor nomeado é passo que depende de alguém lembrar, e essa é a definição de
não-gate.

| # | Passo | Executor | Como o resultado é lido |
|---|---|---|---|
| 1 | Gates locais verdes | `framework/lint/validate-source.sh` (8 checks), `framework/lint/selftest-artifacts.py`, `checks/mutation.sh`, `checks/install-fixture.sh`, `checks/walking-skeleton.sh` | exit code, nunca inspeção visual |
| 2 | Toda mudança tem entrada no `CHANGELOG.md`, classificada `aditiva \| compatível \| breaking` | check 7 de `validate-source.sh` (7a) | entrada sem classificação é **achado**: ausência não é "não é breaking" |
| 3 | Entrada `breaking` exige incremento do **MAIOR** | check 7 de `validate-source.sh` (7a) | exit code |
| 4 | `LATEST` == topo do `CHANGELOG.md` == **tag git anotada** | check 4 de `validate-source.sh` | exit code; tag leve é FAIL |
| 5 | Tag publicada nunca é movida — erro gera tag de correção nova | nenhum executor possível | **declarado como limite**: é disciplina de quem publica, porque o repositório não enxerga o histórico de tags do remoto |
| 6 | Toda decisão citada (`DEC-NNN`) tem arquivo em `docs/decisions/` | check 7 de `validate-source.sh` (7b) | exit code; varre **todo** arquivo de texto do repositório |
| 7 | Toda regra de lint tem executor real, caso falsificante e exemplar conforme | checks 5 e 6 de `validate-source.sh` | exit code; `severity: erro` sem `executado_por` é recusado |
| 8 | A partir da F4: as lacunas da fase que está saindo desapareceram do `GAPS.md` do esqueleto ambulante | `checks/walking-skeleton.sh --check` | exit code; `GAPS.md` em disco tem de bater com o que o executor gera |

O passo 5 é o único sem executor, e está marcado como tal em vez de listado junto com os
outros como se fosse verificado. Num framework anterior **dois** passos deste ritual eram
anunciados como verificados sem nenhum script atrás: uma release saiu com duas seções
`### breaking` e bump MENOR, e uma decisão autodeclarada `fundacional` sem arquivo. O
`EVOLUTION.md` dizia a regra certa. Dizer não é executar.

### O mutation local e o mutation da CI medem a mesma coisa por caminhos diferentes

Localmente, `bash checks/mutation.sh` faz a medição **completa** e emite o veredito do piso
— é o passo 1 do ritual e não mudou.

Na CI a mesma medição roda **shardada**: 4 fatias em paralelo (`--shard I/4 --out`) mais um
job de agregação (`--aggregate`) que soma e decide. **O veredito do piso é do agregador, e
só dele**: fatia que julga a própria taxa é um gate diferente do declarado.

Os dois caminhos foram confrontados na `v0.5.0` e chegaram ao mesmo número — 182/187 — com a
mesma lista de mutantes vivos. Quando divergirem, o defeito é no sharding e não no piso:
confronte rodando a medição completa localmente.

**Consequência para a proteção de branch:** o job `mutation-aggregate` tem de estar entre os
checks obrigatórios. Exigir só `gates` deixaria o piso de mutation fora da proteção, e o
aparato que mede o furo da suíte ficaria verde por não ser olhado — que é a classe de
defeito que o passo 7 deste ritual existe para não ter.

### Push de branch e tag é atômico

```bash
git push --atomic origin <branch> <tag>
```

O `ci.yml` dispara em `push` sem filtro de ref. Push sequencial (branch primeiro, tag
depois) abre uma janela em que o check 4 reprova **corretamente** sobre um estado
transitório: o `LATEST` já diz a versão nova e a tag ainda não existe no remoto. O
vermelho é verdadeiro e o defeito é inexistente — o pior tipo de vermelho, porque ensina
a ignorar o gate. Isso já aconteceu duas vezes nesta linhagem.

### Isenção declarada: `HANDOFF.md`

`HANDOFF.md` é andaime de continuidade entre sessões, declarado no próprio arquivo como
**não-payload**, e **não tem entrada no `CHANGELOG.md`**. Abrir release PATCH para
atualizar nota de continuidade seria a cerimônia que o princípio anti-cerimônia proíbe.

A isenção vale **só** para esse arquivo e **só** enquanto ele existir. Ela está aqui, e
não no próprio `HANDOFF.md`, porque isenção que mora no arquivo isento é autoconcedida.
Quando o andaime deixar de ser útil, o arquivo morre e esta seção sai com ele. O que a
isenção **não** cobre: `HANDOFF.md` continua sujeito ao check 7, e citar `DEC-NNN` sem
arquivo em `docs/decisions/` reprova a partir dele como de qualquer outro arquivo.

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
  `aisldc:managed`;
- a **lista de gates humanos e a condição de obrigatoriedade de cada um**
  (`framework/agent/human-gates.md`). Acrescentar gate é aditivo; **alterar a condição de
  um gate existente é `fundacional`** — mexer em "quando o humano aprova" é mexer no
  contrato de governança, não na documentação dele.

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
