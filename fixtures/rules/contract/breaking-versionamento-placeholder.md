# Contract Check — renomear enabled para active no evento campaign.updated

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
| evento | campaign.updated | `src/a.py` |

## Antes × Depois (OBRIGATÓRIA)

| Campo / elemento | Antes | Depois | Natureza |
|---|---|---|---|
| `enabled` | booleano no payload | removido | removido |
| `active` | ausente | booleano no payload | adicionado |

## Consumers encontrados (OBRIGATÓRIA)

Comando de busca executado:

```bash
rg -n "campaign.updated|\benabled\b" --type py
```

| Consumer | Onde | Como usa | Impacto |
|---|---|---|---|
| serviço de relatórios | `src/b.py:1` | filtra campanhas por enabled | quebra |

## Compatibilidade (OBRIGATÓRIA)

- Classificação: breaking
- Se breaking: o que quebra e para quem — o serviço de relatórios deixa de encontrar enabled e filtra zero campanhas

## Versionamento e convivência (OPCIONAL — obrigatória se a classificação for breaking)

- Estratégia: <campo opcional com default | nova versão do evento | nova rota | janela de convivência>
- Prazo de remoção do antigo: ao fim da janela, confirmada a migração do serviço de relatórios
