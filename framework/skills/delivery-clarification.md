---
skill: "delivery-clarification"
use_when: "Depois da classificação e da seleção de artefatos, antes de escrever a spec. Em Level 3 e acima, sempre; em Level 1 e 2, só quando houver lacuna que mude contrato, regra de negócio, risco, rollout/rollback ou divisão."
loads: [".ai/agent/delivery-router.md", ".ai/agent/level-policy.md"]
avoid_loading: ["templates de implementação", "código fonte do repositório", "docs/", ".ai/deliveries/_archive/"]
---

# Skill: delivery clarification

## Objetivo

Fechar as lacunas que **mudam a entrega** antes do plano — sem transformar o início da
entrega num formulário.

O equilíbrio tem dois lados, e os dois são caros. Perguntar demais faz o humano abandonar o
framework na primeira entrega. Perguntar de menos faz o agente decidir contrato no lugar de
quem responde pelo risco, e essa decisão aparece em produção, não na conversa.

A resolução é um **filtro**, não um limite de simpatia: só é pergunta o que muda
**contrato, regra de negócio, risco, rollout/rollback ou divisão da entrega**. Todo o resto
é **premissa explícita** — decidida com o que já existe no repositório e registrada de
forma contestável.

## Entrada mínima

- O pedido do usuário.
- A saída do discovery, com caminho de arquivo real em cada afirmação sobre o repositório.
- A classificação: nível, risco, gatilhos de escalada.
- A lista (a)/(b) de `.ai/skills/artifact-selection.md`.

## Protocolo

1. **Liste as lacunas**, todas, sem filtrar ainda. Lacuna é qualquer coisa que você não
   sabe e que precisaria saber para escrever a spec: comportamento esperado em caso de
   falha, destino do dado, quem consome a saída, se o volume importa, se existe prazo.
2. **Filtre.** Para cada lacuna, responda: a resposta muda **contrato**, **regra de
   negócio**, **risco**, **rollout/rollback** ou **divisão da entrega**? Se não muda
   nenhuma das cinco, a lacuna **não é pergunta**.
3. **Converta o resto em premissa explícita.** Toda lacuna filtrada para fora vira uma
   entrada em `assumptions` no estado da entrega **e** uma linha na seção *Premissas* da
   spec, no formato do template: a premissa e, em uma linha, o **impacto se ela for
   falsa**. Premissa sem impacto declarado não é contestável, e premissa não contestável é
   decisão tomada em silêncio.
4. **Faça as perguntas filtradas em UMA mensagem**, numeradas, e cada uma com o **default
   que será assumido se não houver resposta**. O default explícito é o que impede a entrega
   de parar: o humano pode responder "os defaults estão bons" numa linha, e isso é uma
   decisão registrada, não uma omissão.
5. **Grave `planning.clarification_done = true`** no estado da entrega — depois de fazer as
   perguntas e de registrar as premissas, nunca antes. O campo é um booleano que o agente
   escreve sobre si mesmo, e a regra que o lê trata **ausência como `false`**: `0`, `1`,
   `"true"` e `"false"` **não** satisfazem o gate. Só `true` booleano.

## Regra de altitude

**Mais de 5 perguntas é sinal de discovery raso.** Não faça a sexta: volte ao discovery.

A razão é concreta. Pergunta que o repositório já responde é pergunta que custa o tempo do
humano para produzir informação que estava em disco — e ensina que o framework não leu o
código antes de falar. Quando a lista de perguntas passa de cinco, a hipótese mais provável
não é que a entrega seja ambígua: é que o discovery não encontrou o que já existe.

Quando voltar ao discovery, nomeie o que foi procurar. "Voltar ao discovery" sem alvo é a
mesma varredura sem fronteira que o fallback do roteador existe para conter.

## Saída esperada

1. **Uma** mensagem com as perguntas filtradas, numeradas, cada uma com o seu default;
2. a lista das lacunas que **viraram premissa**, com o impacto de cada uma se for falsa;
3. `planning.clarification_done = true` no estado da entrega;
4. quando a filtragem devolveu zero perguntas: a declaração explícita de que **não havia
   lacuna que mudasse as cinco coisas**, mais as premissas registradas. Zero pergunta é um
   resultado legítimo e frequente — não é sinal de que a skill não rodou.

## Limites

- **Não decide o que é pergunta do humano.** O filtro das cinco coisas é o critério, e ele
  não é negociável para baixo ("dá pra assumir") nem para cima ("melhor confirmar tudo").
- **Não parafraseia resposta que não houve.** Registrar "o usuário concordou" sem a resposta
  do usuário é fabricação de aprovação, e é o movimento que esta skill existe para não
  precisar. Sem resposta, o que vale é o **default declarado** — e o artefato diz que foi
  o default, não que foi o humano.
- **Não implementa e não planeja.** A spec é da `.ai/skills/spec-planning.md`.
- **Não substitui o checkpoint humano.** Pergunta respondida na conversa não é aprovação de
  Gate 1: mudança de contrato exige `planning.gate1_approved`, e esta skill não escreve
  esse campo — quem o escreve é `.ai/skills/human-checkpoint.md`, com a citação literal e a
  âncora externa. Resposta de clarificação e decisão de gate são **coisas diferentes**:
  uma remove ambiguidade do requisito, a outra autoriza o risco.
