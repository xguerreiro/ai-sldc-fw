# Checkpoint humano — CHK-002

## Identificação

- ID: CHK-002
- Gate: 2 — decisão técnica
- Entrega: FEATURE-001
- Obrigatório: true

## Decisão pedida

Entre as duas estratégias de exclusão do disparo, qual vale: claim por janela de minuto no
banco, ou lock distribuído por campanha?

## Opções

| Opção | O que implica |
|---|---|
| A — claim por janela no banco | nenhum componente novo em produção; a exclusão vale dentro da janela de um minuto |
| B — lock distribuído por campanha | exclusão mais forte e um componente novo para operar, monitorar e recuperar |

## Material de apoio

- `.ai/deliveries/FEATURE-001/design-doc.md` — traz o fluxo, o caminho de falha e a troca entre perder um disparo e duplicar um
- `.ai/deliveries/FEATURE-001/risk-review.md` — traz o achado da restrição de unicidade, que é a ação exigida antes de implementar

## Decisão registrada

- Resultado: approved
- Data: 2026-04-01T09:15:00Z
- Quem decidiu: @mantenedora

## Citação literal

```text
vai na A, mas a restrição de unicidade entra na mesma migração
```

## Âncora externa

- Referência: <https://github.com/org/repo/issues/118#issuecomment-900118>

## Limites desta evidência

A citação literal reduz a autoatestação, mas **não a elimina**: quem transcreve é o
mesmo agente que pediu a aprovação. O que torna esta aprovação verificável por um
terceiro é a **âncora externa** — ela mora fora do arquivo que o agente escreve.
Sem âncora, esta página é a palavra do avaliado sobre si mesmo.
