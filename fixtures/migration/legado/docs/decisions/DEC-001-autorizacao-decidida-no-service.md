# DEC-001 — a decisão de autorização mora no service, numa função própria

## Status

aceita

## Contexto

A checagem de quem pode disparar uma campanha estava em dois lugares: uma validação no
controller e outra dentro do service. As duas divergiram na primeira mudança de papel, e um
papel novo passou a ser aceito por um caminho e recusado pelo outro — o mesmo pedido dava
`200` ou `403` dependendo da rota de entrada. Esta decisão antecede a `FEATURE-001` e é o
que torna `src/campanhas/service.py` o lugar único da regra.

## Decisão

Toda decisão de autorização é tomada no service, em uma função própria, e o controller
apenas a chama.

## Opções consideradas

| Opção | Rejeitada porque |
|---|---|
| decidir no controller, com o service confiando no chamador | o scheduler não passa pelo controller, e o disparo agendado ficaria sem checagem nenhuma |
| middleware genérico por rota | a decisão depende da campanha, não da rota, e o middleware não tem a entidade carregada |
| manter as duas, com um teste que as compare | duas implementações que um teste mantém iguais são uma implementação com um custo a mais |

## Consequências

Positivas:
- um caminho de entrada novo — scheduler, job, CLI — herda a autorização de graça;
- o teste da regra fica em um lugar, e a divergência entre papéis deixa de ser possível.

Negativas aceitas:
- o controller devolve `403` com uma mensagem que foi montada pelo service, o que acopla a
  mensagem de erro da API a uma camada que não conhece HTTP;
- a checagem acontece depois de a entidade ser carregada, então um pedido não autorizado
  custa uma leitura no banco que o controller teria evitado.

## Aprovação

- Quem: @mantenedora
- Quando: 2026-03-02T11:40:00Z
- Citação literal: `fica no service, e a mensagem de erro é problema de outro PR`
