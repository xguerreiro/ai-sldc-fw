# Checkpoint humano — CHK-001

> Um checkpoint, uma decisão. Duas perguntas = dois checkpoints.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca preenchida com "N/A".

## Identificação (OBRIGATÓRIA)

- ID: CHK-001
- Gate: 1 — escopo e contrato
- Entrega: FEATURE-003
- Obrigatório: true

## Decisão pedida (OBRIGATÓRIA)

A exportação de campanhas sai por uma rota nova ou por um parâmetro na rota existente?

## Opções (OPCIONAL — obrigatória quando a decisão não é sim/não)

| Opção | O que implica |
|---|---|
| A — rota nova | `GET /campaigns/export` é contrato novo e aditivo; nenhum consumidor atual muda |
| B — parâmetro na rota existente | muda a semântica de `GET /campaigns` para quem já a chama, e isso é `breaking` |

> Opção sem consequência declarada não é opção.

## Material de apoio (OBRIGATÓRIA)

> Caminhos dos artefatos que o humano precisa ler. NUNCA o código inteiro.

- `contract-check.md` — traz a classificação de compatibilidade e os consumidores encontrados por busca executada
- `spec.md` — traz o requisito que a rota passa a cumprir e o critério de aceite dele

## Decisão registrada (OBRIGATÓRIA)

- Resultado: approved
- Data: 2026-12-04T09:50:00Z
- Quem decidiu: xguerreiro

## Citação literal (OPCIONAL — obrigatória em Level 3+ quando o resultado é approved)

> As palavras de quem aprovou, COPIADAS. Não resumidas, não normalizadas, não traduzidas.
> Se a resposta tinha condição, a condição vem na citação — é ela que muda a entrega.
> PROIBIDO: "o usuário aprovou", "aprovou a opção 2", "houve consenso", "foi dado o go".

```text
aprovo, mas o CSV sai por rota propria
```

## Âncora externa (OPCIONAL — obrigatória em Level 5, e em Level 3+ quando o repositório tem `gh`)

- Referência: <https://github.com/org/repo-cobaia/issues/3#issuecomment-700003>

## Limites desta evidência (OBRIGATÓRIA)

> Texto fixo. Não editar.

A citação literal reduz a autoatestação, mas **não a elimina**: quem transcreve é o
mesmo agente que pediu a aprovação. O que torna esta aprovação verificável por um
terceiro é a **âncora externa** — ela mora fora do arquivo que o agente escreve.
Sem âncora, esta página é a palavra do avaliado sobre si mesmo.
