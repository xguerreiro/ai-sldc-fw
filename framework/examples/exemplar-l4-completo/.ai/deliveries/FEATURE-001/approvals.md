# Aprovações humanas — FEATURE-001

## Gate 1 — Escopo e contrato

### CHK-001

- ID: CHK-001
- Gate: 1
- Obrigatório: true
- Decisão pedida: o escopo está certo — disparo automático a cada 60 segundos, com tabela
  nova de claim e sem reagendamento de falha?
- Material de apoio: `.ai/deliveries/FEATURE-001/planning.md` — o bloco de spec traz os
  quatro requisitos e o que ficou fora de escopo; o bloco de contrato traz a tabela nova, a
  busca de consumidores executada e a classificação `aditiva`
- Resultado: approved
- Data: 2026-04-01T09:10:00Z
- Quem decidiu: @mantenedora

```text
escopo ok, sem reagendamento nessa primeira
```

- Âncora externa: <https://github.com/org/repo/issues/118#issuecomment-900110>

## Gate 2 — Decisão técnica

### CHK-002

- ID: CHK-002
- Gate: 2
- Obrigatório: true
- Decisão pedida: entre as duas estratégias de exclusão do disparo, qual vale — claim por
  janela de minuto no banco, ou lock distribuído por campanha?
- Material de apoio: `.ai/deliveries/FEATURE-001/planning.md` — o fluxo e o caminho de
  falha, com a troca entre perder um disparo e duplicar um; e
  `.ai/deliveries/FEATURE-001/safety.md` — o achado da restrição de unicidade, que é a ação
  exigida antes de implementar
- Resultado: approved
- Data: 2026-04-01T09:15:00Z
- Quem decidiu: @mantenedora

| Opção | O que implica |
|---|---|
| A — claim por janela no banco | nenhum componente novo em produção; a exclusão vale dentro da janela de um minuto |
| B — lock distribuído por campanha | exclusão mais forte e um componente novo para operar, monitorar e recuperar |

```text
vai na A, mas a restrição de unicidade entra na mesma migração
```

- Âncora externa: <https://github.com/org/repo/issues/118#issuecomment-900118>
- Decisão de arquitetura registrada: nenhuma — a escolha entre A e B não contradiz nem
  substitui `DEC-001`, e a troca que ela resolve está no fluxo de `planning.md`

## Gate 3 — PR Review

### CHK-003

- ID: CHK-003
- Gate: 3
- Obrigatório: true
- PR: PR-001
- Decisão pedida: mergear PR-001?
- Material de apoio: `.ai/deliveries/FEATURE-001/review-record-PR-001.md` — o que o PR
  garante e o que ele NÃO garante, a triagem independente com a âncora do run, e a análise
  do diff contra o combinado
- Resultado: approved
- Data: 2026-04-01T11:55:00Z
- Quem decidiu: @mantenedora

```text
pode mergear
```

- Âncora externa: <https://github.com/org/repo/pull/118#pullrequestreview-900118>

## Limites desta evidência

A citação literal reduz a autoatestação, mas **não a elimina**: quem transcreve é o
mesmo agente que pediu a aprovação. O que torna esta aprovação verificável por um
terceiro é a **âncora externa** — ela mora fora do arquivo que o agente escreve.
Sem âncora, esta página é a palavra do avaliado sobre si mesmo.

E consolidar os registros num arquivo **não** reduz a separação dos gates: o que o
verificador lê é `human_checkpoints{}` no `delivery-state.json`, item por item, com o campo
`gate` de cada um. Uma seção deste arquivo sem o item correspondente no estado não aprova
nada, e um item no estado sem a seção aqui não tem registro para um terceiro ler.
