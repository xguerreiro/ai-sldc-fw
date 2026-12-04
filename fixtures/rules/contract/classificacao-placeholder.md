# Contract Check — exportar campanhas em CSV (FEATURE-001)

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
