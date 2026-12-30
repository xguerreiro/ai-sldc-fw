---
skill: "cross-delivery-dependency"
use_when: "No início de uma entrega nova, ANTES do fatiamento; e antes de preparar PR. Existe mais de uma entrega aberta no repositório."
loads: [".ai/deliveries/*/delivery-state.json", ".ai/deliveries/*/planning.md e .ai/deliveries/*/intake.md — a seção Fatias"]
avoid_loading: [".ai/deliveries/_archive/", "entregas com final_status no enum", "código fonte", ".ai/examples/"]
---

# Skill: dependência entre entregas

## Objetivo

Descobrir, **antes de fatiar**, que outra entrega aberta disputa um arquivo, muda um contrato
que esta consome, ou precisa mergear antes desta.

A razão de ser uma skill própria: o estado de uma entrega é completo **sobre ela mesma**, e
cego sobre as outras. Duas entregas bem planejadas, cada uma com fronteira declarada e tasks
disjuntas **internamente**, colidem no merge — e o lugar onde a colisão aparece é o pior
possível, porque as duas já estão prontas.

## Entrada mínima

- O estado desta entrega.
- Os estados das **outras entregas ativas**: `final_status` nulo, fora de qualquer diretório
  com prefixo `_`.
- As **tabelas de fatias** dessas entregas, pelos arquivos permitidos.

**Nunca** `.ai/deliveries/_archive/` — diretório com prefixo `_` não é entrega — e nunca
entrega com `final_status` em `closed` ou `frozen`: entrega parada não disputa arquivo com
ninguém.

## Protocolo

1. **Enumere as entregas abertas**, por `final_status` nulo. Entrega sem estado em disco
   conta como **aberta** (fail-closed): em Level 1 e 2 o estado é opcional, e tratar a
   ausência como "não existe" apagaria exatamente a entrega pequena que está tocando o mesmo
   arquivo.
2. **Compare os arquivos permitidos**, task por task, entre esta entrega e cada uma das
   outras. Interseção é **conflito agendado**, e a regra `cross-delivery-conflict` o acusa nas
   **duas** entregas.

   Compare os caminhos **na forma em que os cards os escrevem**: `src/a.py` e `./src/a.py`
   são o mesmo arquivo para o merge e caminhos diferentes para a comparação.
3. **Procure o contrato que uma muda e a outra consome.** É o conflito que **não** aparece na
   interseção de arquivos: a outra entrega altera o payload de um evento, e esta o consome —
   nenhum arquivo em comum, e uma das duas quebra no merge. A entrada é o `contract-check.md`
   de cada entrega aberta, quando existir.
4. **Decida a ordem de merge entre entregas**, quando houver dependência, e nomeie o motivo —
   qual elemento, não "porque depende".
5. **Preencha `cross_delivery_dependencies{}`** no estado desta entrega:
   - `depends_on`: as entregas que precisam mergear antes, com o motivo;
   - `conflicts_with`: as entregas que disputam arquivo ou contrato.
6. **Reporte.** O conflito entre entregas é decisão de quem conduz as duas: a saída pode ser
   reordenar merges, refatiar uma das tasks, ou aceitar o conflito com a janela declarada.
   **Nenhuma das três é decisão desta skill.**
7. **Rode de novo antes de preparar PR.** Entrega nova pode ter aberto no intervalo, e o
   conflito que não existia no planejamento existe no merge.

## Saída esperada

- `cross_delivery_dependencies{}` preenchido no estado desta entrega;
- a lista das entregas abertas conferidas, **nominalmente** — incluindo as que não
  conflitam, porque "não há conflito" só vale com a lista do que foi olhado;
- o relato do conflito, quando houver, com o arquivo ou o contrato em disputa.

## Limites

- **O que tem regra é o FATO, não esta declaração.** `cross-delivery-conflict` compara os
  arquivos permitidos dos cards e acusa a interseção; o bloco
  `cross_delivery_dependencies{}` **não tem regra que o leia**. A inversão é deliberada e
  está declarada em `.ai/templates/delivery-state.md`: uma regra que lesse `conflicts_with`
  cobraria do avaliado a declaração do próprio conflito, que é precisamente a declaração que
  ele tem incentivo para não escrever. Preencher o bloco não silencia o achado; deixá-lo
  vazio não o cria.
- **Não resolve o conflito.** Não reordena merge, não refatia task da outra entrega, não
  edita o estado alheio. **Estado de outra entrega é leitura**, sempre.
- **Não detecta conflito semântico sem contrato escrito.** Duas entregas que mudam o mesmo
  comportamento por caminhos diferentes, sem contract-check em nenhuma das duas, passam. O
  que esta skill compara é **arquivo permitido** e **contrato declarado**.
- **A comparação é do que está DECLARADO, não do que o diff fará.** Entrega que toca arquivo
  fora dos seus arquivos permitidos é invisível aqui — e é achado de escopo, que mora no
  relatório de implementação e no PR review.
