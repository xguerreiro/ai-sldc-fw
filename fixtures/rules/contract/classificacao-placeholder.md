# Planejamento — exportar campanhas em CSV (FEATURE-001)

## Objetivo e problema (OBRIGATÓRIA)

Permitir que o time de marketing baixe a lista de campanhas sem pedir acesso ao banco.
O pedido hoje chega por ticket e é atendido à mão, uma vez por semana.

## Requisitos funcionais (OBRIGATÓRIA)

- REQ-001: O sistema DEVE expor GET /campaigns/export devolvendo CSV das campanhas visíveis ao solicitante

## Critérios de aceite (OBRIGATÓRIA)

### REQ-001
- Dado um solicitante com acesso a duas campanhas
- Quando ele chama GET /campaigns/export
- Então o CSV traz duas linhas de dado e uma de cabeçalho

## Fora de escopo (OBRIGATÓRIA)

- exportação em XLSX

## Rastreabilidade (OBRIGATÓRIA)

| REQ | Task | Critério |
|---|---|---|
| REQ-001 | TASK-001 | 200 com duas linhas e cabeçalho |

## Superfície afetada (OBRIGATÓRIA)

| Tipo | Identificação | Arquivo |
|---|---|---|
| API REST | GET /campaigns/export | `src/a.py` |

## Antes × Depois (OBRIGATÓRIA)

| Campo / elemento | Antes | Depois | Natureza |
|---|---|---|---|
| `GET /campaigns/export` | rota inexistente | rota devolvendo text/csv | adicionado |

## Consumers encontrados (OBRIGATÓRIA)

Comando de busca executado:

```bash
rg -n "campaigns/export" --type py
```

| Consumer | Onde | Como usa | Impacto |
|---|---|---|---|
| painel interno | `src/b.py:1` | monta o link de download na tela de campanhas | requer ajuste |

## Compatibilidade (OBRIGATÓRIA)

- Classificação: <aditiva | compatível | breaking>
