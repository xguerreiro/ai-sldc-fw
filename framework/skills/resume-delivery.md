---
skill: "resume-delivery"
use_when: "Intenção de retomar trabalho já começado: 'continue a feature', 'retome a entrega', 'onde paramos?', 'o que falta na FEATURE-001?'."
loads: [".ai/deliveries/<delivery-id>/delivery-state.json", "git log das linhas Delivery:/Task:/Req: da entrega", "o artefato apontado por next_action"]
avoid_loading: ["artefatos intermediários da entrega", "docs/", ".ai/examples/", ".ai/deliveries/_archive/", "entregas que não sejam a retomada"]
---

# Skill: resume-delivery

## Objetivo

Responder **"onde paramos?"** lendo **o estado da entrega e o `git log`**, e nomear o
**próximo passo executável** — sem re-planejar, sem recarregar a entrega inteira e sem
reconstruir decisões que já estão registradas. O estado guarda o que o git não sabe; o git
guarda o que foi feito. Quando discordam, vale o commit.

## Entrada mínima

- O id da entrega, quando o humano o disse; ou a descoberta dos estados em
  `.ai/deliveries/*/delivery-state.json` quando não.
- O `git log` do repositório, só pelas linhas `Delivery: <id>`, `Task:` e `Req:`.
- Nada mais. Esta skill **não** abre fatias, relatório, classificação nem discovery para
  montar o resumo.

## Protocolo

1. **Localize o estado.** Procure `.ai/deliveries/<delivery-id>/delivery-state.json`.
   - Diretório com prefixo `_` (por exemplo `_archive/`) **não é entrega**: ignore.
   - **Nenhum estado encontrado** → não existe entrega a retomar. Diga isso e pare: a
     ausência de estado é um resultado, não um convite a investigar o repositório. Se o
     humano quer começar algo, a intenção é outra e a rota é outra.
   - **Mais de um estado com `final_status` nulo** → **pare e pergunte** qual entrega
     retomar. Escolher sozinho é escolher o trabalho de outra pessoa.
   - **Estado fora do lugar canônico** (um nível mais fundo, ou com extensão diferente de
     `.json`) → **é achado**, não alternativa aceitável. Reporte o caminho encontrado e não
     o use como fonte antes de o humano decidir.

2. **Leia o estado.** Os campos que interessam ao resumo:
   `id`, `title`, `status`, `level`, `risk`, `current_stage`, `tasks`,
   `open_questions`, `assumptions`, `final_status`, `next_action`.

3. **Leia os commits da entrega.** `git log --format='%h %s%n%b'` filtrado pela linha
   `Delivery: <id>`: cada commit é uma fatia feita, com a task e os REQ que fechou.
   Confronte com o `status` de cada task, pela regra de conflito de
   `.ai/agent/state-machine.md` ("Retomada"): **commit é fato, nota é intenção**.
   - task em `done` sem commit que a nomeie → a implementação não está provada: reporte;
   - task em `pending`, `ready` ou `blocked` com commit que a nomeia → o estado está
     atrasado: reporte o commit como o que vale, e não o contradiga;
   - sem git, ou fora de repositório → diga que o confronto não foi feito.

4. **Recuse estado que não se compreende.** Se o arquivo não é JSON válido, tem chave
   duplicada, ou tem campo em forma inesperada: **pare e reporte**. Forma não compreendida
   é erro, nunca "ausência de achado" — e um resumo construído sobre leitura parcial é pior
   do que nenhum resumo, porque parece informação.

5. **Entrega já encerrada.** `final_status` em `closed` ou `frozen` → a entrega **não é
   retomada**. Diga que está encerrada, diga em que `status` ela terminou, e pare. Reabrir
   entrega fechada é decisão humana.

6. **Nomeie o próximo passo a partir de `next_action`.**
   - `next_action` preenchido e executável → é o próximo passo. Repita-o, não o reescreva.
   - `next_action` vazio, placeholder ou não executável → **é lacuna do estado**. Diga isso
     e pergunte, em vez de inventar o próximo passo. Inventar aqui é re-planejar.
   - **Nunca** troque o `next_action` registrado por um que pareça melhor. Quem escreveu o
     estado tinha contexto que esta retomada não tem.

7. **Carregue, no máximo, UM artefato a mais:** o que o `next_action` aponta. Esse é o
   limite declarado da política de carregamento para esta intenção
   (`.ai/agent/context-loading-policy.md`).

8. **Valide a pré-condição antes de qualquer transição.** Retomar **não** transiciona o
   estado por conta própria. Se o próximo passo implica mudar `status`, o guard da aresta
   vale integralmente (`.ai/agent/state-machine.md`), e guard marcado `[pendente: F<N>]`
   **não** é guard satisfeito.

9. **Reporte** no formato da saída esperada abaixo, e pare. Retomar é um ato de leitura; a
   execução do próximo passo é outra passada pela rota.

## Saída esperada

- **Entrega**: `id` — `title`.
- **Onde parou**: `status` e `current_stage`, com `level` e `risk`.
- **Tasks**: quantas em cada `status`, nomeando as que estão `blocked`, e o commit de cada
  fatia feita (hash curto e assunto).
- **Divergências estado × git**, quando houver, cada uma com o commit que vale.
- **Pontos abertos**: `open_questions`, uma linha cada. Lista vazia é dito como vazia.
- **Próximo passo**: literalmente o `next_action` do estado.
- **O que foi lido**: o caminho do estado, o `git log` e, se houve, o único artefato
  adicional.
- **Achados**, quando existirem: estado fora do lugar, forma não compreendida,
  `next_action` ausente, mais de uma entrega aberta.

## Limites

- **Não re-planeja.** Não divide task, não reclassifica nível, não propõe estratégia nova.
- **Não recarrega artefato intermediário.** Discovery, classificação e relatórios antigos
  ficam em disco; o estado é o resumo deles, e é por isso que ele existe.
- **Não escreve o estado.** Retomar é leitura. A primeira escrita vem da etapa que o
  `next_action` pede, com `updated_at` e `transitions` conforme as regras de escrita.
- **Não transiciona.** Nem "para adiantar", nem porque o próximo estado parece óbvio.
- **Não preenche `next_action` ausente.** Lacuna é reportada, não suprida.
- **Não resume duas entregas na mesma resposta.** Uma retomada, uma entrega.
