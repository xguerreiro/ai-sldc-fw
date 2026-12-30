# Spec — exportar campanhas em CSV

## Objetivo (OBRIGATÓRIA)

Permitir que o time de marketing baixe a lista de campanhas sem pedir acesso ao banco.
O pedido hoje chega por ticket e é atendido à mão, uma vez por semana.

## Requisitos funcionais (OBRIGATÓRIA)

- REQ-001: O sistema DEVE expor GET /campaigns/export devolvendo CSV das campanhas visíveis ao solicitante
- REQ-002: SE a exportação exceder 10 mil linhas, ENTÃO o sistema DEVE responder 413 sem iniciar a leitura

## Critérios de aceite (OBRIGATÓRIA)

### REQ-001
- Dado um solicitante com duas campanhas visíveis
- Quando ele chama GET /campaigns/export
- Então a resposta é 200 com duas linhas de dado e um cabeçalho

### REQ-002
- Dado um solicitante com 10001 campanhas visíveis
- Quando ele chama GET /campaigns/export
- Então a resposta é 413 e nenhuma consulta de leitura é emitida

## Requisitos não funcionais (OBRIGATÓRIA)

- o separador é vírgula — se falsa, impacto: planilhas em locale pt-BR abrem em uma coluna

## Fora de escopo (OBRIGATÓRIA)

- filtro por período na exportação
- filtro por periodo na exportação
- filtro por status na exportação
- filtro por canal na exportação
- filtro por dono na exportação
- filtro por tag na exportação
- filtro por origem na exportação

## Rastreabilidade (OBRIGATÓRIA)

| REQ | Task | Critério |
|---|---|---|
| REQ-001 | TASK-001 | 200 com duas linhas e cabeçalho |
| REQ-002 | TASK-001 | 413 sem consulta de leitura |
