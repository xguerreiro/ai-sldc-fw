# Spec — exportar campanhas em CSV

## Objetivo (OBRIGATÓRIA)

Permitir o download da lista de campanhas sem acesso ao banco.

## Requisitos funcionais (OBRIGATÓRIA)

- REQ-001: O sistema DEVE expor GET /campaigns/export devolvendo CSV das campanhas visíveis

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

## Fatias

| Task | Objetivo | REQ | Arquivos permitidos | Fora de escopo | Verificação | Depende de |
|---|---|---|---|---|---|---|
| TASK-001 | ler as campanhas visiveis | REQ-001 | `src/a.py`, `src/b.py` | alterar o formato de saída | `python3 -m pytest tests -q` | — |
| TASK-002 | serializar em CSV | REQ-001 | `src/a.py` | alterar a leitura | `python3 -m pytest tests -q` | `TASK-001` |
