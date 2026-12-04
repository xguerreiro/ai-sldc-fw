# Contract Check — esqueleto ambulante (FEATURE-003)

## Superfície afetada (OBRIGATÓRIA)

| Tipo | Identificação | Arquivo |
|---|---|---|
| config | esqueleto do estado da entrega | `framework/templates/delivery-state.md` |

## Antes × Depois (OBRIGATÓRIA)

| Campo / elemento | Antes | Depois | Natureza |
|---|---|---|---|
| `planning` | ausente do esqueleto | objeto com quatro booleanos em false | adicionado |

## Consumers encontrados (OBRIGATÓRIA)

Comando de busca executado:

```bash
grep -rn "planning" framework/ checks/
```

| Consumer | Onde | Como usa | Impacto |
|---|---|---|---|
| motor de lint | `framework/lint/check-artifacts.py:1` | lê os quatro booleanos de planning | requer ajuste |

## Compatibilidade (OBRIGATÓRIA)

- Classificação: aditiva
