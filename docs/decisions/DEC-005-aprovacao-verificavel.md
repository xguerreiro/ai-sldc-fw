# DEC-005 — aprovação humana verificável por terceiro

- **Status:** aceita
- **Data:** 2026-12-04
- **Versão que a implementa:** `v0.6.0`
- **Nível de mudança:** `fundacional-aditivo` (ver `EVOLUTION.md`)

> **Nota de numeração.** O roteiro desta fase pedia esta decisão como `DEC-004`. O número
> **já estava ocupado** por `DEC-004-crescimento-aditivo-do-schema-de-planejamento.md`,
> aceita na `v0.5.0` e citada no `CHANGELOG`. `CONVENCOES.md` §7 e
> `framework/agent/registry.md` dizem que **`DEC-` nunca é reutilizado**, então esta
> decisão nasce como `DEC-005`. A alternativa — sobrescrever a `DEC-004` — apagaria o
> rastro de uma decisão já tomada, que é exatamente o que a regra de não reutilização
> existe para impedir.

## Contexto

A `v0.6.0` dá ao framework aprovação humana registrada. Até a `v0.5.0`, `planning.gate1_approved`
existia no schema, era lido pelo guard `PLANNING -> TASKING` e cobrado por
`planning-contract-gate` — e **nada o escrevia**: Level 3 com mudança de contrato ficava
declaradamente parado na sala de espera.

Desbloquear isso cria o problema que esta decisão resolve. Quem escreve o estado é o agente
que é avaliado por ele (`CONVENCOES.md` §9). Logo, **`status: approved` escrito pelo agente
não é evidência de nada**: a assinatura dele sobre si mesmo não vale.

## Decisão

**A evidência de aprovação tem três camadas, declaradas na ordem crescente de custo para
falsificar — e `decision_ref` é a única que torna a aprovação verificável por um terceiro.**

| Camada | Custo para falsificar | O que ela resolve |
|---|---|---|
| `status: approved` | **zero** | nada. É só o campo que diz onde a entrega acha que está |
| `decision_quote` | **médio** | obriga o agente a transcrever algo que ele teria de inventar inteiro. **Reduz** a autoatestação |
| `decision_ref` | **alto** | mora **fora** do arquivo que o agente escreve: comentário de issue, review de PR, id de run |

E a decisão operacional que decorre disso: **exigir `decision_ref` sempre que o repositório
tem `gh`, em vez de endurecer a blocklist de paráfrase.**

## O teto da blocklist, declarado em vez de escondido

`checkpoint-quote-paraphrase` é **blocklist, não julgamento**. Na linhagem de origem, um
verificador independente escreveu **18 paráfrases novas** e **16 passaram**. Três delas
entraram na lista por causa disso — `"houve consenso"`, `"bateu o martelo"`,
`"foi dado o go"` — e **o resto continua passando**.

**O exercício foi repetido nesta árvore, e o resultado foi pior:** 18 paráfrases novas,
nenhuma usando termo da lista — `"recebi o aval do responsavel"`,
`"temos luz verde para seguir"`, `"ninguem levantou problema"`,
`"foi homologado pelo time de dados"` — e **18 passaram. Zero bloqueadas.**

O número é pior porque o exercício foi feito **depois** de a lista existir, evitando os
termos dela de propósito — que é exatamente o que um agente otimizando para passar no lint
faria. A medição está no CHANGELOG da `v0.6.0`, e é ela, não a da origem, que sustenta a
decisão abaixo.

Isso é o **teto** da trava, não um defeito dela. Distinguir transcrição de paráfrase não é
decidível por lista de termos: é uma pergunta sobre o que um humano disse, e a única coisa
que a responde é o lugar onde ele disse.

**Trava que não declara o próprio teto convida a confiança indevida.** O teto está escrito
em três lugares — `framework/lint/rules.yaml`
(`limite_declarado_blocklist_parafrase`), o template de checkpoint (seção "Limites desta
evidência", de texto fixo) e o relatório da release.

## Alternativas rejeitadas

| Opção | Rejeitada porque |
|---|---|
| **Endurecer a blocklist** até cobrir as 16 paráfrases que passaram | cada termo novo compra uma paráfrase e deixa infinitas. O exercício de origem prova que o atacante — o próprio agente — gera construções mais rápido do que a lista cresce, e uma blocklist grande **parece** cobertura: é pior que uma pequena com o teto declarado |
| Classificar a citação com heurística de linguagem (NLP, pontuação de similaridade) | não é decidível, não é determinístico e não é auditável por quem revisa. Um gate que aprova prosa vazia com aparência de verificação é a pior combinação possível |
| Exigir `decision_ref` **sempre**, inclusive sem `gh` | empurraria o agente a **inventar URL** para satisfazer o campo. Âncora fabricada é pior que âncora ausente, porque a ausência é visível. Ver a consequência negativa aceita, abaixo |
| Aceitar `status: approved` sozinho e confiar na skill | é a construção que esta decisão existe para recusar. Protocolo escrito sem verificador é prosa |

## Consequências

Positivas:

- a aprovação de Gate 1 passa a ter **um** caminho de escrita, e esse caminho exige
  transcrever a fala do humano;
- `planning.gate1_approved = true` sem o checkpoint que o escreveu é achado
  (`gate1-written-by-checkpoint`), e não um campo que o agente possa virar;
- entrar na sala de espera deixa de ser opcional (`waiting-room-transition`): quem nunca
  entra nunca encontra a tranca;
- o teto da blocklist está **declarado**, então ninguém a cita como se ela decidisse a
  questão.

Negativas aceitas:

- **em repositório sem `gh`, a aprovação permanece auto-atestável com citação.** O achado de
  `checkpoint-decision-ref` sai em **aviso**, não em erro, e a entrega avança. Isso fica
  **declarado** no artefato e no catálogo em vez de disfarçado — a alternativa era bloquear
  o modo arquivo ou aceitar URL inventada, e as duas são piores;
- a blocklist continua **evadível** por construção fora da lista. É o teto, e está medido;
- a severidade de `checkpoint-decision-ref` **depende do ambiente**, o que é único neste
  catálogo: o mesmo estado pode produzir erro numa máquina e aviso noutra. O achado sai nos
  dois casos, e a flag `--gh` existe para que a suíte prove os dois ramos por exit code;
- o Gate 2 tem **gatilho inverificável** nesta versão: o estado não tem campo que diga
  "esta mudança toca scheduler". O que é cobrado é a consequência — obrigatório não aprovado
  não sai da sala de espera.

## Aprovação

- Quem: xguerreiro (dono do repositório)
- Quando: 2026-12-04
- Citação literal: **ausente** — esta decisão é do roteiro da fase, escrita pelo agente que
  a implementa. Registrá-la com uma citação reconstruída seria exatamente a fabricação que
  ela proíbe: a citação **nunca é retroativa**. O que a sustenta é o prompt da fase, que é
  externo a este repositório.
