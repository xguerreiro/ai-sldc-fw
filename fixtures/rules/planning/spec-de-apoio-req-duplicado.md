# Spec — exportar campanhas em CSV

## Objetivo (OBRIGATÓRIA)

Permitir o download da lista de campanhas sem acesso ao banco.

## Requisitos funcionais (OBRIGATÓRIA)

- REQ-001: O sistema DEVE expor GET /campaigns/export devolvendo CSV das campanhas visíveis
- REQ-001: O sistema DEVE recusar a exportação acima de 10 mil linhas

## Critérios de aceite (OBRIGATÓRIA)

### REQ-001
- Dado um solicitante com duas campanhas visíveis
- Quando ele chama GET /campaigns/export
- Então a resposta é 200 com duas linhas de dado e um cabeçalho

## Premissas (OBRIGATÓRIA)

- o separador é vírgula — se falsa, impacto: planilhas pt-BR abrem em uma coluna

## Fora de escopo (OBRIGATÓRIA)

- filtro por período na exportação

## Rastreabilidade (OBRIGATÓRIA)

| REQ | Task | Critério |
|---|---|---|
| REQ-001 | TASK-001 | 200 com duas linhas e cabeçalho |
