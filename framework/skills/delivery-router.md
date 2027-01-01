---
skill: "delivery-router"
use_when: "Primeira mensagem de uma conversa, ou qualquer mensagem que declare intenção nova: pedir mudança, pedir implementação, pedir verificação. Roda antes de qualquer leitura de código."
loads: ["AGENTS.md — o núcleo", ".ai/agent/delivery-router.md — por seção, na carga completa do núcleo", ".ai/agent/context-loading-policy.md — por seção, na carga completa do núcleo", ".ai/agent/level-policy.md — por seção, na carga completa do núcleo", ".ai/agent/operating-modes.md"]
avoid_loading: [".ai/deliveries/_archive/", ".ai/examples/", "docs/", "skills de outras intenções", "templates que a etapa roteada não usa"]
---

# Skill: delivery router

## Objetivo

Converter a mensagem do usuário em **uma** etapa operacional com modo declarado, ou numa
**parada reportada** — sem exigir que o usuário conheça skill, comando ou artefato.

## Entrada mínima

- A mensagem do usuário.
- `AGENTS.md` do repositório: o núcleo, com a tabela "intenção → arquivo a carregar".
- `.ai/agent/delivery-router.md`, por seção (a rota da etapa, a seção de segurança e a
  parada por gate pendente), nos casos da seção "Carga completa" do núcleo; inteiro só em
  intenção não mapeada e em conflito entre fontes.

Nada além disso é necessário para rotear. Abrir código antes de rotear é trabalho feito
contra a rota errada.

## Protocolo

1. **Leia a mensagem como intenção, não como ordem de execução.** Identifique o verbo de
   intenção e o objeto da mudança.
2. **Case a intenção** com uma das dez da tabela do núcleo (`AGENTS.md`). O casamento é
   por sentido, não por palavra exata.
3. **Se nenhuma rota casar:** aplique o **fallback obrigatório** de
   `.ai/agent/delivery-router.md` e **pare**. Uma mensagem, três partes: rota mais próxima e
   por quê; o que ficaria descoberto; a alternativa de tratar como intenção nova fora do
   framework. A decisão é humana — não execute a rota próxima por iniciativa própria.
4. **Carregue o conjunto da etapa** segundo `.ai/agent/context-loading-policy.md`. Não
   carregue skill que a rota não pediu.
5. **Declare o modo** que assume (`.ai/agent/operating-modes.md`) antes de agir.
6. **Na rota "iniciar mudança", classifique antes de planejar**, com
   `.ai/skills/change-classification.md`.
7. **Aplique a bifurcação de segurança.** Level 1 ou 2 **e** sem contrato, schema,
   segurança, dado sensível ou operação crítica → siga enxuto. Qualquer outro caso → faça a
   carga completa do núcleo e siga o caminho de planejamento do nível. Não existe parada por
   nível: o que para a entrega é o gate (seção "Parada por gate pendente").
8. **Entregue o controle** à skill da etapa, nomeando-a.

## Saída esperada

Uma das duas, nunca as duas:

- **Rota aberta:** intenção identificada, modo declarado, skill da etapa nomeada, nível
  (quando a rota o exige) e a próxima ação concreta; ou
- **Parada reportada:** o motivo da parada (intenção não mapeada) na forma exigida,
  terminando numa decisão do humano.

## Limites

- **Não implementa feature grande depois de uma frase como "vou implementar X".** A frase é
  intenção de mudança, não autorização para codar. Esta é a regra que a skill existe para
  não deixar o agente violar.
- Não classifica por conta própria: delega a `.ai/skills/change-classification.md`.
- Não redeclara os níveis nem o orçamento de diff: a fonte é `.ai/agent/level-policy.md`.
- Não produz substituto improvisado de artefato ou gate, nem plano de tasks no corpo da
  mensagem de parada (seção "Intenção não mapeada" de `.ai/agent/delivery-router.md`).
- Não escolhe pelo humano no fallback de intenção não mapeada.
- Não carrega skill por semelhança de texto — carregamento é propriedade do roteador e de
  `.ai/agent/context-loading-policy.md`.
