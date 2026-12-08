# Contract Check — scheduler de disparo de campanhas (FEATURE-001)

## Superfície afetada

| Tipo | Identificação | Arquivo |
|---|---|---|
| scheduler | ciclo de disparo de campanhas | `src/campanhas/scheduler.py` |
| schema de banco | tabela `disparo_claim` | `src/campanhas/repository.py` |

## Antes × Depois

| Campo / elemento | Antes | Depois | Natureza |
|---|---|---|---|
| tabela `disparo_claim` | inexistente | tabela com chave única `chave` | adicionado |
| disparo de campanha | script manual, uma vez ao dia | ciclo automático a cada 60s | alterado |

## Consumers encontrados

Comando de busca executado:

```bash
rg -n "disparar|disparo_claim" --type py
```

| Consumer | Onde | Como usa | Impacto |
|---|---|---|---|
| nenhum consumidor externo | — | a busca não encontrou chamador fora de `src/campanhas` | nenhum |

## Compatibilidade

- Classificação: aditiva
