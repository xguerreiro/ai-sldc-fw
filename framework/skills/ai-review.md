---
skill: "ai-review"
use_when: "Quando um PR está aberto para revisão e a entrega entra em REVIEWING_PR: triagem ampla e automática do diff, da task e do contrato, feita por quem NÃO escreveu o código."
loads: [".ai/templates/review-record.md", "o diff do PR", "a linha de fatia de cada task incluída", ".ai/deliveries/<delivery-id>/planning.md — só se a entrega tiver um", ".ai/context/ dos temas que o diff toca"]
avoid_loading: ["o implementation-report do autor, ANTES de formar julgamento próprio", "docs/", ".ai/examples/", "entregas que não são a ativa"]
---

# Skill: ai review

## Objetivo

Fazer **triagem ampla** do que o PR trouxe — scope creep, ausência de teste, contrato
divergente, arquitetura violada, edge case, estouro de orçamento, risco operacional,
rollback ausente, inconsistência entre descrição e diff — e registrar **em que modo** a
triagem foi feita.

A instância se chama **`review-record-PR-NNN.md`** e vive em
`.ai/deliveries/<delivery-id>/ai-review-PR-NNN.md`. O modo e a âncora moram em
`prs.<PR>.ai_review_mode` e `prs.<PR>.independence_evidence`, no `delivery-state.json`.

**Esta skill é a única que escreve esses dois campos.** Nenhuma outra skill, nenhum outro
comando e nenhum modo os escreve.

## O problema que esta skill existe para resolver: autor == revisor

Uma AI Review feita **na mesma sessão que implementou** herda todas as premissas do autor,
**inclusive as erradas**. Ela não revisa: relê. E o reler é indistinguível do revisar no
artefato produzido, porque o artefato tem a mesma forma nos dois casos.

Daí o protocolo abaixo começar pela sessão, e não pelo diff.

## Protocolo

1. **Em Level 4 e 5, rode em sessão ou sub-agente NOVO.** Não é recomendação: é o passo 1.
2. **Não receba o `implementation-report` do autor antes de formar julgamento próprio.**
   Leia o **diff**, a **task** e o **contrato**; forme a opinião; **só então**, se precisar,
   consulte o relatório.

   O motivo é concreto: o relatório é a narrativa de quem escreveu o código, e ler a
   narrativa primeiro substitui a pergunta "o que este diff faz?" pela pergunta "o diff
   confirma o que o relatório diz?". A segunda é muito mais fácil de responder sim.
3. **Percorra as nove seções de achado** do template. Cada uma é preenchida com conteúdo
   **ou com a palavra `nenhum`**. `nenhum` é um **resultado** — "procurei e não achei" —, e
   seção **vazia** é reprovação (`ai-review-sections-filled`).
4. **Registre o modo** em `prs.<PR>.ai_review_mode`: `independent` ou `self_reviewed`
   (`.ai/agent/registry.md`). Em Level 4 e 5, declarar é **obrigatório** —
   `ai-review-mode-required`.
5. **Sendo `independent`, registre a ÂNCORA** em `prs.<PR>.independence_evidence`: id de
   sub-agente, link de run, ou timestamp de sessão distinta. `independent` **sem** âncora
   não distingue independência de **afirmação**.
6. **`self_reviewed` é modo degradado VÁLIDO**, permitido quando não há mecanismo de
   sub-agente — e **sempre declarado, nunca silencioso**.
7. **Recomende com UM valor do enum** `ai_review_recommendation`. Dois valores na linha é
   reprovação (`enum-ai-review`).
8. **Em Level 3 ou abaixo, DELETE a seção "Modo de revisão" do artefato.** Ela é
   `(OPCIONAL — obrigatória se Level 4 ou 5)`, e preenchê-la fora disso é **fabricar**: o
   artefato passaria a declarar um modo que ninguém exigiu e que nada verifica naquele
   nível. Seção opcional não aplicável é **deletada**, nunca preenchida com `N/A`.

## A assimetria que esta skill constrói, e por que ela é assim

| Situação | Consequência no lint |
|---|---|
| `independent` **sem** `independence_evidence` | **erro** |
| `self_reviewed` | **aviso**, sempre, em toda ocorrência — e nenhuma flag o promove a erro |

**Sem a segunda metade, declarar independência sai mais barato que declarar a verdade.** É
exatamente o que aconteceu na linhagem de origem: `self_reviewed` emitia aviso e
`independent` não emitia **nada**. O modo honesto custava mais que o modo falso, e o campo
deixou de medir independência — passou a medir coragem.

A correção não é "avisar menos no degradado": é **cobrar a âncora no independente**. Ver
`docs/decisions/DEC-006-autor-nao-e-revisor.md` no repositório do framework.

## Saída esperada

- `.ai/deliveries/<delivery-id>/ai-review-PR-NNN.md`, no formato do template, com **todas**
  as seções obrigatórias preenchidas ou com `nenhum`, e a seção de modo **deletada** quando
  o nível não a exige;
- `prs.<PR>.ai_review_mode` preenchido, e `prs.<PR>.independence_evidence` quando o modo é
  `independent`;
- a recomendação registrada, com **um** valor do enum;
- a transição `REVIEWING_PR -> WAITING_HUMAN_REVIEW` registrada, quando o guard permitir.

## Limites

- **AI Review é triagem. Ela não aprova e não reprova um merge.** `ok_for_human_review` diz
  que a triagem terminou, não que a mudança é aceitável
  (`.ai/agent/quality-model.md`).
- **Não substitui o PR Review.** A análise do diff contra a task é
  `.ai/skills/pr-review.md`, e é outra SEÇÃO do mesmo arquivo, de propósito: o
  `review-record-PR-NNN.md` traz as duas, em blocos separados, cada um com o seu enum.
- **Não inventa âncora.** Âncora fabricada é **pior** que âncora ausente, porque a ausência
  é visível. Sem mecanismo de sub-agente, o modo é `self_reviewed` e isso fica escrito.
- **A âncora é aferida por FORMA, não por conferibilidade.** O verificador recusa campo
  ausente, vazio ou em placeholder; ele **não** diz se o sub-agente existiu. O limite está
  declarado em `.ai/lint/rules.yaml`
  (`limite_declarado_ancora_de_independencia`) em vez de fingido como cobertura.
- **Não declara `independent` por ter aberto um arquivo novo.** Sessão nova é sessão nova:
  contexto que não carrega as premissas do autor. Uma seção nova na mesma conversa não é.
