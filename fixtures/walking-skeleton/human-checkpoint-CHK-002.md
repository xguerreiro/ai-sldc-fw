# Checkpoint humano — CHK-002

> Um checkpoint, uma decisão. Duas perguntas = dois checkpoints.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca preenchida com "N/A".

## Identificação (OBRIGATÓRIA)

- ID: CHK-002
- Gate: 3 — PR review
- Entrega: FEATURE-003
- Obrigatório: true

## Decisão pedida (OBRIGATÓRIA)

O PR-001 pode ser mergeado como está?

## Material de apoio (OBRIGATÓRIA)

> Caminhos dos artefatos que o humano precisa ler. NUNCA o código inteiro.

- `pr-description-PR-001.md` — o que o PR muda, o que ele garante e o que ele NÃO garante
- `pr-review-PR-001.md` — o diff conferido contra a task, com a decisão sobre o escopo
- `ai-review-PR-001.md` — a triagem ampla, com o modo em que ela foi feita

## Decisão registrada (OBRIGATÓRIA)

- Resultado: approved
- Data: 2026-12-04T12:20:00Z
- Quem decidiu: xguerreiro

## Citação literal (OPCIONAL — obrigatória em Level 3+ quando o resultado é approved)

> As palavras de quem aprovou, COPIADAS. Não resumidas, não normalizadas, não traduzidas.
> Se a resposta tinha condição, a condição vem na citação — é ela que muda a entrega.
> PROIBIDO: "o usuário aprovou", "aprovou a opção 2", "houve consenso", "foi dado o go".

```text
manda, o limite do CSV por rota propria ficou claro na descricao
```

## Âncora externa (OPCIONAL — obrigatória em Level 5, e em Level 3+ quando o repositório tem `gh`)

- Referência: <https://github.com/org/repo-cobaia/pull/4#pullrequestreview-700004>

## Limites desta evidência (OBRIGATÓRIA)

> Texto fixo. Não editar.

A citação literal reduz a autoatestação, mas **não a elimina**: quem transcreve é o
mesmo agente que pediu a aprovação. O que torna esta aprovação verificável por um
terceiro é a **âncora externa** — ela mora fora do arquivo que o agente escreve.
Sem âncora, esta página é a palavra do avaliado sobre si mesmo.
