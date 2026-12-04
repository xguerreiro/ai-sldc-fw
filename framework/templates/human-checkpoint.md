# Checkpoint humano — CHK-<NNN>

> Um checkpoint, uma decisão. Duas perguntas = dois checkpoints.
> Seção `(OPCIONAL)` não aplicável é DELETADA, nunca preenchida com "N/A".

## Identificação (OBRIGATÓRIA)

- ID: CHK-<NNN>
- Gate: <1 — escopo e contrato | 2 — decisão técnica | 3 — PR review | 4 — learning>
- Entrega: FEATURE-<NNN>
- Obrigatório: <true | false>

## Decisão pedida (OBRIGATÓRIA)

<uma frase, respondível com sim/não ou com a escolha de uma opção nomeada abaixo>

## Opções (OPCIONAL — obrigatória quando a decisão não é sim/não)

| Opção | O que implica |
|---|---|
| A — <nome> | <consequência em 1 linha> |
| B — <nome> | <consequência em 1 linha> |

> Opção sem consequência declarada não é opção.

## Material de apoio (OBRIGATÓRIA)

> Caminhos dos artefatos que o humano precisa ler. NUNCA o código inteiro.

- `<caminho do artefato>` — <por que importa para esta decisão>

## Decisão registrada (OBRIGATÓRIA)

- Resultado: <approved | rejected | pending>
- Data: <ISO 8601 UTC>
- Quem decidiu: <nome ou handle>

## Citação literal (OPCIONAL — obrigatória em Level 3+ quando o resultado é approved)

> As palavras de quem aprovou, COPIADAS. Não resumidas, não normalizadas, não traduzidas.
> Se a resposta tinha condição, a condição vem na citação — é ela que muda a entrega.
> PROIBIDO: "o usuário aprovou", "aprovou a opção 2", "houve consenso", "foi dado o go".

```text
<transcrição literal>
```

## Âncora externa (OPCIONAL — obrigatória em Level 5, e em Level 3+ quando o repositório tem `gh`)

- Referência: <URL de comentário de issue/PR, id de review, ou identificador conferível>

## Limites desta evidência (OBRIGATÓRIA)

> Texto fixo. Não editar.

A citação literal reduz a autoatestação, mas **não a elimina**: quem transcreve é o
mesmo agente que pediu a aprovação. O que torna esta aprovação verificável por um
terceiro é a **âncora externa** — ela mora fora do arquivo que o agente escreve.
Sem âncora, esta página é a palavra do avaliado sobre si mesmo.
