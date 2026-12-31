---
skill: "spec-review-lens"
use_when: "Quando há porta de mão única — contrato, schema, dependência nova ou escrita em terceiro —, em qualquer nível, ANTES do checkpoint do Gate 1, e a cada revisão da spec até o Gate 1 aprovar."
loads: [".ai/deliveries/<delivery-id>/planning.md", ".ai/deliveries/<delivery-id>/planning.md", ".ai/agent/registry.md#Esquemas de ID"]

avoid_loading: ["código fonte", "a opinião de outra revisão", "design doc", "a tabela de fatias", ".ai/examples/", "docs/"]
---

# Skill: lente adversarial de spec

## Objetivo

Atacar o **artefato de requisito** antes de ele virar compromisso. O produto é uma lista de
achados sobre a spec, cada um com a seção atacada e **o que mudaria se o achado fosse
aceito**.

A razão de ela rodar **antes** do Gate 1, e não depois, é de custo e cabe numa linha:
**requisito ruim que passa custa a entrega inteira; código ruim que passa custa um PR.** O
Gate 1 pergunta "estamos construindo a coisa certa?" — e ele não pode ser o primeiro a ler a
spec com desconfiança.

## Quando roda

**Pela porta de mão única, não pelo nível.** A lente roda quando a mudança tem uma decisão
difícil de desfazer: contrato (`planning.has_contract_change`), schema
(`has_schema_change`), dependência nova (`has_new_dependency`) ou escrita em sistema de
terceiro (`writes_third_party`). Quem grava os quatro é a classificação. Só o booleano
`false` fecha a porta: ausência conta como aberta (`spec-lens-before-gate1`). Um Level 3 com
schema novo passa pela lente; um Level 4 sem nenhuma porta aberta, não.

A lente ataca também as duas seções de risco da spec: `Nunca pode acontecer` (o mecanismo
impede mesmo? o teste falharia sem ele?) e `Comportamento externo` (o que está `assumido`, e
o que muda se for falso?).

## Entrada mínima

- A **spec** da entrega (`.ai/deliveries/<delivery-id>/planning.md`). É o artefato central.
- Os arquivos de `.ai/context/` cujos temas a spec toca, pela tabela por tema de
  `.ai/agent/context-loading-policy.md`.
- A **classificação** da mudança: nível, risco e os gatilhos de escalada avaliados.
- O **contract-check**, quando existir.

**Nada mais.** Em particular, duas ausências são exigência de protocolo:

- **não recebe código.** Abrir o código aqui troca a pergunta: o revisor passa a julgar
  **viabilidade de implementação**, que é a pergunta do design, e o requisito ruim atravessa
  a revisão sem ninguém tê-lo lido **como requisito**;
- **não recebe a opinião de outra revisão.** O isolamento é o que a torna útil. Uma lente
  que já sabe o que o design concluiu **confirma o design**.

## Protocolo

1. **Leia a spec inteira uma vez, sem anotar.** O objetivo é entender o que ela promete.
2. **Ataque em seis vias, uma por vez, percorrendo a spec de novo em cada uma.** Seis
   passadas estreitas acham mais que uma passada larga, porque cada via tem um critério
   diferente de "isto está errado":

   | Via | A pergunta |
   |---|---|
   | requisito **ambíguo** | duas pessoas competentes implementariam isto de formas diferentes? |
   | requisito **não testável** | existe um comando ou uma observação que decide se ele foi cumprido? |
   | requisito **ausente** | o que o usuário vai pedir **depois** e não está aqui? |
   | **critério que passa com implementação errada** | qual é a implementação mais preguiçosa que satisfaz este critério? |
   | **premissa que, se falsa, muda a entrega** | o que esta spec assume sobre o sistema, e o que acontece se não for verdade? |
   | **consequência de segunda ordem** | o que esta mudança torna **possível** que ninguém pediu? |
3. **Para cada achado, escreva três coisas**: a **seção da spec** atacada, o achado em uma
   frase, e **o que mudaria na entrega** se ele fosse aceito. Achado sem a terceira parte é
   observação, não achado — quem lê não sabe se vale parar por ele.
4. **Nomeie o que você não conseguiu atacar.** Requisito cuja avaliação dependeria de ler o
   código, ou de informação que a spec não traz, entra como **limite declarado** em vez de
   como silêncio. Silêncio é indistinguível de cobertura.
5. **Grave `planning.spec_review_done = true`** quando a lista existir e tiver sido
   entregue. O campo marca que a lente **rodou**, nunca que a spec está boa.
6. **Rode de novo a cada revisão da spec, até o Gate 1 aprovar.** Spec que mudou depois da
   lente é spec que a lente não leu.

## Saída esperada

- A **lista de achados**, apresentada a quem decide o Gate 1, com a seção e a consequência
  de cada um;
- a lista do que **não** foi atacado, com o motivo;
- `planning.spec_review_done = true` no estado da entrega.

## Limites

- **Os achados são INSUMO do Gate 1, nunca substituto dele.** Esta skill não aprova e não
  reprova a spec: ela entrega a quem decide uma lista do que pode estar errado. Tratar a
  lista como veredito é o agente decidindo o escopo da entrega.
- **Não corrige a spec.** Reescrever o requisito atacado na mesma passada apaga o achado: o
  artefato fica melhor e ninguém sabe que ele estava ruim. A correção é outra passada, por
  quem escreve a spec.
- **Não propõe design.** "Isto seria melhor com uma fila" é resposta da pergunta errada. O
  que a lente diz é que o requisito não decide entre as duas formas — e **essa** é a falha.
- **Não transforma achado em task.** Fatiar é `.ai/skills/task-slicing.md`, e depois do
  Gate 1.
- **A profundidade da lente depende de quem a roda.** Ela é um procedimento de atenção, não
  um verificador: nenhum executor afere se as seis vias foram realmente percorridas. O que o
  lint cobra é a **ordem** (`spec-lens-before-gate1`): o campo em `true` antes do Gate 1
  aprovado. Qualidade de achado não é decidível por regra, e fingir que é produziria um gate
  que aprova prosa vazia.
