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
| <módulo/serviço/cliente> | `<caminho:linha>` | <1 frase> | <nenhum> |

## Compatibilidade (OBRIGATÓRIA)

- Classificação: aditiva
