# Spec — esqueleto ambulante: travessia Level 3 de NEW a DONE

## Objetivo (OBRIGATÓRIA)

Exercitar a composição da máquina de estados com uma entrega Level 3 real.
A travessia prova que os guards escritos em fases diferentes não se contradizem.

## Requisitos funcionais (OBRIGATÓRIA)

- REQ-001: O sistema DEVE registrar cada mudança de status em transitions na mesma escrita
- REQ-002: SE a pré-condição de uma aresta não for satisfeita, ENTÃO o sistema DEVE manter o status atual

## Critérios de aceite (OBRIGATÓRIA)

### REQ-001
- Dado um estado com status avançado
- Quando a cadeia de transitions é lida
- Então o último to da cadeia é igual ao status corrente

### REQ-002
- Dado um guard ativo cuja pré-condição falha
- Quando o executor avalia a aresta
- Então o status permanece inalterado e o motivo fica em open_questions

## Premissas (OBRIGATÓRIA)

- a cadeia cobre o caminho feliz — se falsa, impacto: os ramos de bloqueio ficam sem prova

## Fora de escopo (OBRIGATÓRIA)

- os ramos BLOCKED, justificados como não exercitados no README deste diretório

## Rastreabilidade (OBRIGATÓRIA)

| REQ | Task | Critério |
|---|---|---|
| REQ-001 | TASK-001 | último to igual ao status |
| REQ-002 | TASK-001 | status inalterado com motivo registrado |
