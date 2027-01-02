---
skill: "artifact-selection"
use_when: "Logo depois da classificação e ANTES de abrir qualquer template, do Level 2 em diante. Level 1 não carrega esta skill: o resultado dele é fixo, nenhum artefato."
loads: [".ai/agent/level-policy.md — por seção, na carga completa do núcleo", ".ai/agent/delivery-router.md — por seção, na carga completa do núcleo"]
avoid_loading: ["templates que ainda não foram selecionados", "docs/", ".ai/examples/", ".ai/deliveries/_archive/", "entregas que não são a ativa"]
---

# Skill: artifact selection

## Objetivo

Decidir **quais artefatos esta entrega vai produzir** e, com o mesmo peso, **quais ela
deliberadamente não vai produzir** — com o motivo de cada omissão escrito em uma linha.

A regra que governa esta skill é absoluta e não tem exceção por nível:

> **Artefato que não reduz risco nem responde decisão é proibido.**

Proibido, não desencorajado. Level 3 não é Level 4 com menos entusiasmo: é um conjunto
**menor** de artefatos. Produzir o conjunto completo "por segurança" é a forma mais comum
de um framework de governança ser abandonado pelo time, e o abandono não é gradual — é uma
decisão tomada no dia em que o custo do processo passa o custo do defeito que ele evita.

## Entrada mínima

- A classificação: **nível** (1 a 5), **risco**, e os gatilhos de escalada avaliados um a
  um (`.ai/skills/change-classification.md`).
- A saída do discovery: arquivos afetados com caminho real, padrões aplicáveis,
  desconhecidos que restaram.
- Se a mudança toca borda pública, e se o que ela toca é **puramente aditivo** — a
  distinção está em `.ai/agent/delivery-router.md`.

Sem classificação não há seleção: escolher artefato antes de conhecer o nível é escolher o
processo e depois justificar o tamanho.

## Protocolo

1. **Leia o nível** da classificação. A fonte única dos níveis é
   `.ai/agent/level-policy.md`; esta skill não redeclara nem a tabela nem o orçamento de
   diff.
### A unidade de seleção é a SEÇÃO, não o arquivo

Os artefatos de uma entrega moram em no máximo **seis** arquivos, e os de planejamento num
só — `planning.md`. A lista (a) desta skill passou a nomear **blocos**, e
isso muda uma coisa só: o que você decide. O arquivo vem junto com o primeiro bloco que a
entrega merece, e **não** arrasta os outros.

A tentação que a consolidação cria é nova e precisa ser dita: **preencher a seção porque ela
está no template.** Ela é a mesma cerimônia de antes com um custo aparente menor, e a regra
absoluta não mudou — seção que não reduz risco nem responde decisão é **deletada**, nunca
preenchida com `N/A`.

2. **Monte a lista (a) — o que SERÁ gerado**, a partir do nível:
   - **Level 1** — esta skill não é carregada (núcleo, linha "iniciar mudança"), e o
     resultado é fixo: nenhum artefato durável. Nem `intake.md`, nem tabela de fatias, nem verificação escrita,
     nem diretório de entrega. A saída é um resumo na conversa.
   - **Level 2** — **um** arquivo, o **intake** (`.ai/templates/intake.md`): nível, risco,
     critérios decisivos, a tabela `## Fatias` com arquivos permitidos em lista fechada, a
     seção `Verificação` de cada task e premissas. Estado da entrega é **opcional**. Em
     Level 2 o discovery é leve e vive na conversa.
   - **Level 3** — **sem** intake: o **bloco de classificação** e o **bloco de spec** de
     `.ai/templates/planning.md`, com as fatias e a verificação no mesmo arquivo,
     **estado da entrega** (obrigatório a partir deste nível) e, **somente se a mudança
     tocar contrato**, o **bloco de contrato** do mesmo arquivo. O bloco de spec é o
     **único** bloco de planejamento do nível — as seções de design, mapa e estratégia de
     PRs são **deletadas**.

     E o **registro de aprovação** (`.ai/templates/approvals.md`), **somente quando um
     gate de `.ai/agent/human-gates.md` é obrigatório** — Gate 1 por mudança de contrato,
     Gate 2 por decisão técnica crítica. **Aprovação não é artefato de nível: é artefato de
     gate.** Uma entrega Level 3 sem contrato e sem decisão crítica não abre nenhum, e
     abrir "por segurança" é a cerimônia que a regra de altitude proíbe — gate em excesso
     vira borracha de carimbo.

     Havendo decisão de arquitetura na resposta do humano, o **decision-log**
     (`.ai/templates/decision-log.md`), que vive em `docs/decisions/` do repositório e
     **não** no diretório da entrega.
   - **Level 4** — o de Level 3 mais os blocos de **design**, **mapa da entrega** e
     **estratégia de PRs** de `.ai/templates/planning.md`, e a lista (a) é **conjuntiva**;
     mais, quando a entrega é **operacional**, o **bloco de rollback** de
     `.ai/templates/safety.md`. A lente adversarial de spec não entra por nível: ela roda
     antes do Gate 1 quando há porta de mão única, em qualquer nível, como no Level 3.

     **Aqui a regra absoluta não autoriza omissão.** Nos níveis 1 a 3 um artefato sai da
     lista (a) quando não reduz risco; no Level 4 os três blocos são exigidos pelo
     guard de saída de `PLANNING`, e a omissão de qualquer um é achado de
     `l4-planning-artifacts` — um por campo. A saída legítima para "este artefato não
     reduz risco nesta entrega" é **reclassificar para Level 3 com a premissa registrada**,
     nunca entregar o Level 4 sem ele.
   - **Level 5** — o de Level 4 mais o **bloco de revisão de risco** de
     `.ai/templates/safety.md`, mais o bloco de rollback **sempre**, mais **aprovação
     humana ancorada** (citação literal **e** âncora externa no registro de aprovação).
   O arquivo da lista (a) **nasce do gerador**, nunca de cópia do template à mão: é o passo 6
   de `.ai/skills/change-classification.md`, que grava o `intake.md` ou o `planning.md` só
   com as seções do nível e das condições, e o `delivery-state.json`. Seção que o esqueleto
   não trouxe e a entrega exige, como `Requisitos não funcionais` ou `Tasks paralelas`, é
   acrescentada a partir do template, pela condição da marca do cabeçalho.
3. **Monte a lista (b) — o que **não** será gerado, com o motivo em uma linha cada.** Esta
   lista é obrigatória e é o que torna a skill auditável. Ela **não** tem seção em disco: a
   ausência do arquivo ou da seção é o estado correto de uma fase pulada. Ela vive no relato
   ao humano (passo 6) e, quando há estado, nos `not_required` de `artifacts` (passo 5).
   Exemplo de linha legítima: *"não geramos o bloco de contrato porque nenhuma borda
   pública muda: o campo é interno ao service e não aparece em resposta, evento nem
   schema."*

   **A lista (b) nomeia seção com a mesma precisão com que nomeava arquivo.** "não geramos
   `planning.md`" é resposta de Level 1 e 2; em Level 3 a resposta é "não geramos os blocos
   de design, mapa e estratégia de PRs, porque são Level 4". Omissão declarada por atacado é
   omissão não decidida.
4. **Confronte cada item da lista (a) com a regra absoluta.** Para cada artefato que você
   pretende gerar, responda em uma frase: **qual risco ele reduz** ou **qual decisão ele
   responde**. Artefato sem resposta sai da lista (a) e entra na lista (b) com o motivo
   *"não reduz risco nem responde decisão"*.
5. **Registre a seleção no estado da entrega**, quando ele existir: cada chave de
   `artifacts` recebe `pending`, `done` ou `not_required`. O gerador já grava a seleção
   que o nível e as flags decidem; confira cada chave e corrija a que esta entrega decide
   diferente. `not_required` é a forma como a
   lista (b) sobrevive à sessão — e é por isso que ela não pode ser `pending` "por
   enquanto".
6. **Reporte as duas listas ao humano, juntas, em uma mensagem.** A lista (b) nunca é
   omitida por ser a lista do que não foi feito: é exatamente ela que o humano usa para
   discordar antes de o custo ser pago.

## Saída esperada

Três coisas, sempre:

1. **lista (a)**, com o arquivo e a **seção** de cada bloco e o risco/decisão que ele
   cobre;
2. **lista (b)**, com uma linha de motivo por bloco não gerado, no relato ao humano;
3. **os valores escritos em `artifacts`** do estado da entrega, quando há estado — ou a
   declaração explícita de que o nível não exige estado.

Em Level 1 a lista (a) é **vazia** sem carregar esta skill. Isso não é omissão: é o resultado.

## Limites

- **Não redeclara níveis nem orçamento de diff**: referencia `.ai/agent/level-policy.md`.
- **Não classifica.** Receber o nível é entrada desta skill, não trabalho dela.
- **Não escreve conteúdo de artefato.** Seleciona; quem preenche é a skill do artefato.
- **Não gera bloco de nível acima do classificado.** As seções de Level 4 e 5 — design,
  mapa da entrega, estratégia de PRs, revisão de risco e rollback — **estão no template**, e
  estar no template **não** é autorização para preencher: quem decide é o nível, e seção que
  não reduz risco nem responde decisão é proibida. Um Level 2 que preenche as cinco não é um
  Level 2 cuidadoso: é cerimônia, que é o modo mais comum de um framework de governança ser
  abandonado pelo time.
- **Não deixa seção não aplicável no arquivo.** Seção `(OPCIONAL)` que não se aplica é
  **deletada**, nunca preenchida com `N/A` e nunca mantida vazia com o rótulo: seção vazia
  com rótulo ensina que o artefato tem conteúdo onde não tem, e passa a ser preenchida por
  reflexo nas próximas vezes. Quem a cobra é `template-no-na`.
- **Não gera substituto improvisado de artefato que o framework não tem.** Pedir à skill que
  "faça o equivalente" de algo ausente é pedir substituto improvisado, que é pior que
  artefato ausente: ocupa o lugar do gate e some com o sinal de que o gate não existe.
- **Não transforma ausência silenciosa em decisão.** Artefato que simplesmente não apareceu
  não está na lista (b) — e o que não está na lista (b) não foi decidido.
