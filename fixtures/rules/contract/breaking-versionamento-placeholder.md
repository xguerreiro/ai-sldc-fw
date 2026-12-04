# Contract Check — renomear enabled para active no evento campaign.updated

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
