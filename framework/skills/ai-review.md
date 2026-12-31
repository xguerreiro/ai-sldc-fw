---
skill: "ai-review"
use_when: "A partir do Level 2, quando um PR está aberto e a entrega entra em REVIEWING_PR: revisão por sub-agente novo, com o prompt fixo, sobre o pedido literal, o plano e o diff."
loads: [".ai/templates/review-record.md", ".ai/agent/registry.md#ai_review_mode", ".ai/agent/registry.md#ai_review_recommendation", "o pedido literal do usuário", ".ai/deliveries/<delivery-id>/planning.md — ou intake.md no Level 2"]
avoid_loading: ["a seção Verificação do autor", "resumo de quem implementou", "docs/", ".ai/examples/", "entregas que não são a ativa"]
---

# Skill: ai review

## Objetivo

Revisar o PR com um revisor que **não** escreveu o código e que recebe só o que o usuário
pediu e o que foi planejado. A revisão roda **sempre a partir do Level 2**; o Level 1 não
tem revisão.

A instância é a parte de triagem do `review-record-PR-NNN.md`, em
`.ai/deliveries/<delivery-id>/`. O modo e a âncora moram em `prs.<PR>.ai_review_mode` e
`prs.<PR>.independence_evidence`, no `delivery-state.json`. **Esta skill é a única que
escreve esses dois campos.**

## Por que o prompt é fixo

Revisão feita na sessão que implementou herda as premissas do autor, inclusive as erradas:
ela relê, não revisa. E revisão feita por sub-agente com um prompt **escrito pelo autor**
herda as mesmas premissas pelo prompt: o resumo do autor decide o que o revisor procura.
Por isso o prompt é copiado palavra por palavra, e só as três vagas mudam.

## Protocolo

1. **Abra um sub-agente novo** e envie o prompt fixo abaixo, com as três vagas
   preenchidas: o **pedido literal** do usuário, copiado da conversa, o **caminho do plano**
   (`planning.md`, ou `intake.md` no Level 2) e o **comando do diff**. Nada mais: nenhum
   resumo, nenhuma explicação, nenhuma seção `Verificação`.
2. **Registre o prompt enviado** na seção `Prompt do revisor`, dentro de um bloco cercado.
   O lint confere cada trecho fixo e as três vagas (`ai-review-fixed-prompt`).
3. **Só é achado o que uma sonda descartável confirmou.** Cada linha de `Achados
   confirmados` tem o defeito, a sonda entre crases e o que ela mostrou
   (`ai-review-finding-probed`). O que o revisor suspeita e não confirmou vai em `Notas`.
4. **Uma passada de correção, e nenhuma segunda revisão.** Corrija os achados confirmados,
   registre em `Passada de correção` o que mudou e siga para o Human Review. Revisar de novo
   até passar faz do revisor alguém que negocia com o autor.
5. **Registre o modo** em `prs.<PR>.ai_review_mode` (`independent` ou `self_reviewed`,
   `.ai/agent/registry.md#ai_review_mode`) e, sendo `independent`
, a **âncora** em
   `prs.<PR>.independence_evidence`: o id do sub-agente, um link de run ou o timestamp de
   uma sessão distinta. A partir do Level 2, declarar o modo é obrigatório
   (`ai-review-mode-required`).
6. **Sem mecanismo de sub-agente, o modo é `self_reviewed`**, com o mesmo prompt fixo, e
   isso fica escrito. É modo degradado válido, e sai em aviso.
7. **Recomende com UM valor do enum** `ai_review_recommendation` (`enum-ai-review`).

## Prompt fixo do revisor

```text
Você revisa uma mudança que não escreveu. Você recebe o pedido literal do usuário, o
caminho do plano e o comando que mostra o diff, e nada mais: não leia a seção
Verificação nem o resumo de quem implementou antes de formar o seu julgamento.

Procure: o que o diff faz além do pedido; critério do plano sem teste; contrato
diferente do declarado no plano; padrão do repositório contrariado; caso de borda não
tratado; arquivo fora dos permitidos da fatia; risco operacional, como duplicidade,
entidade presa em estado intermediário ou perda de mensagem; rollback ausente quando o
plano o exige; descrição do PR que não corresponde ao diff.

Só é achado o que você confirmou com uma sonda descartável: um comando, um teste ou um
script que você rodou, cuja saída mostra o defeito, e que não fica no repositório. Para
cada achado, devolva o defeito em uma frase, a sonda e o que ela mostrou. O que você
suspeita e não confirmou é nota, e vai numa lista separada.

Termine com um único valor: ok_for_human_review, request_changes ou
needs_human_judgment.

Pedido literal:
<pedido literal>

Plano:
<caminho do plano>

Diff:
<comando do diff>
```

## A assimetria do modo

| Situação | Consequência no lint |
|---|---|
| `independent` **sem** `independence_evidence` | **erro** |
| `self_reviewed` | **aviso**, sempre — e nenhuma flag o promove a erro |

Sem a segunda metade, declarar independência sairia mais barato que declarar a verdade.

## Saída esperada

- a parte de triagem do `review-record-PR-NNN.md`, com as seis seções preenchidas ou com
  `nenhum`;
- `prs.<PR>.ai_review_mode` preenchido, e `prs.<PR>.independence_evidence` quando o modo é
  `independent`;
- a transição `REVIEWING_PR -> WAITING_HUMAN_REVIEW`, quando o guard permitir.

## Limites

- **AI Review é triagem.** `ok_for_human_review` diz que a triagem terminou, não que a
  mudança é aceitável (`.ai/agent/quality-model.md`). Quem decide merge é o Human Review.
- **Não inventa âncora.** Âncora fabricada é pior que âncora ausente, porque a ausência é
  visível.
- **O lint afere forma, não procedência.** Ele confere que o prompt registrado é o fixo e
  que cada achado tem sonda; não confere que foi esse o texto enviado, que o pedido é
  literal, nem que o sub-agente existiu (`limite_declarado_prompt_fixo` e
  `limite_declarado_ancora_de_independencia` em `.ai/lint/rules.yaml`).
- **Uma seção nova na mesma conversa não é sessão nova.** Sessão nova é contexto que não
  carrega as premissas do autor.
