# Aprovações humanas — <entrega>

> **Nome do arquivo da instância: `approvals.md`**, dentro de
> `.ai/deliveries/<delivery-id>/`.
> O nome é contrato, não preferência. Instância fora do padrão existe em disco e é
> **invisível ao lint** — artefato presente e governança ausente.
>
> **Um gate, uma seção. Um checkpoint, uma decisão. Duas perguntas = dois checkpoints.**
> Seção `(OPCIONAL)` de gate não aberto é **deletada**, nunca preenchida com `N/A`.
>
> **Nenhuma aprovação substitui outra, e isto não é convenção deste arquivo: é o
> mecanismo.** O que decide cada gate mora em `human_checkpoints{}` do
> `delivery-state.json`, um item por `CHK-NNN`, cada um com o seu campo `gate`. Os guards
> de `.ai/agent/state-machine.md#Transições e guards` leem **por gate**: o Gate 1 destranca
> `PLANNING -> TASKING` com mudança de contrato, o Gate 2 é a perna de "todo checkpoint
> obrigatório aprovado com citação" do guard L4+, e o Gate 3 destranca
> `WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED`. Consolidar os **registros** num arquivo não
> consolida as **decisões**: aprovação de escopo não é aprovação de estratégia técnica, e
> nenhuma das duas é aprovação de merge. Ver `.ai/agent/human-gates.md#O que nenhum gate faz`.

>
> **Em Level 5, `decision_quote` E `decision_ref` são obrigatórios** em pelo menos um
> checkpoint `approved`, e quem o cobra é `l5-approval-anchored`. A citação reduz a
> autoatestação; a âncora é o que um terceiro confere.
>
> **Esta nota de uso, e toda nota em citação (`>`) deste arquivo, é deletada no artefato
> preenchido.**
>
> **Este arquivo consolida o que até a `v1.1.0` era um arquivo por checkpoint**
> (`human-checkpoint-CHK-NNN.md`). A substituição e o motivo estão em
> `docs/decisions/DEC-010-consolidacao-de-artefatos-de-entrega.md` no repositório do
> framework.

## Gate 1 — Escopo e contrato (OPCIONAL — obrigatória quando a mudança toca API pública, evento externo, schema de banco, integração externa, ou é visível para produto)

> **Pergunta deste gate: estamos construindo a coisa certa?** O insumo é o bloco de spec e
> o bloco de contrato de `planning.md` — não o diff, que ainda não existe.
> Aprovado, este gate é o **único** lugar que escreve `planning.gate1_approved = true`.

### CHK-<NNN>

- ID: CHK-<NNN>
- Gate: 1
- Obrigatório: <true | false>
- Decisão pedida: <uma frase, respondível com sim/não ou com a escolha de uma opção nomeada abaixo>
- Material de apoio: `<caminho do artefato>` — <por que importa para esta decisão>
- Resultado: <approved | rejected | pending>
- Data: <ISO 8601 UTC>
- Quem decidiu: <nome ou handle>

Opções, quando a decisão não é sim/não. Opção sem consequência declarada não é opção.

| Opção | O que implica |
|---|---|
| A — <nome> | <consequência em 1 linha> |
| B — <nome> | <consequência em 1 linha> |

Citação literal — obrigatória em Level 3+ quando o resultado é `approved`. As palavras de
quem aprovou, COPIADAS. Não resumidas, não normalizadas, não traduzidas. Se a resposta
tinha condição, a condição vem na citação — é ela que muda a entrega. PROIBIDO: "o usuário
aprovou", "aprovou a opção 2", "houve consenso", "foi dado o go".

```text
<transcrição literal>
```

- Âncora externa: <URL de comentário de issue/PR, id de review, ou identificador conferível>

## Gate 2 — Decisão técnica (OPCIONAL — obrigatória quando a mudança envolve concorrência, scheduler, fila ou evento, migração de dados, autorização, consistência transacional ou rollback complexo)

> **Pergunta deste gate: a estratégia técnica é aceitável?** É o gate do **como**, e existe
> porque a estratégia errada em concorrência, ordem de migração ou autorização não aparece
> no diff: aparece em produção, meses depois.

### CHK-<NNN>

- ID: CHK-<NNN>
- Gate: 2
- Obrigatório: <true | false>
- Decisão pedida: <uma frase>
- Material de apoio: `<caminho do artefato>` — <por que importa para esta decisão>
- Resultado: <approved | rejected | pending>
- Data: <ISO 8601 UTC>
- Quem decidiu: <nome ou handle>

| Opção | O que implica |
|---|---|
| A — <nome> | <consequência em 1 linha> |
| B — <nome> | <consequência em 1 linha> |

```text
<transcrição literal>
```

- Âncora externa: <URL de comentário de issue/PR, id de review, ou identificador conferível>
- Decisão de arquitetura registrada: `<DEC-NNN em docs/decisions/>` ou "nenhuma"

## Gate 3 — PR Review (OPCIONAL — obrigatória sempre que a entrega chega a merge)

> **Pergunta deste gate: a mudança preserva ou melhora a saúde do código?** O insumo é
> `review-record-<PR-NNN>.md`, e a divisão que vale é: **AI Review é triagem; PR Review é
> análise do diff; Human Review decide merge.** Nenhuma recomendação da triagem e nenhuma
> decisão do PR Review aprova merge.

### CHK-<NNN>

- ID: CHK-<NNN>
- Gate: 3
- Obrigatório: <true | false>
- PR: PR-<NNN>
- Decisão pedida: mergear PR-<NNN>?
- Resultado: <approved | rejected | pending>
- Data: <ISO 8601 UTC>
- Quem decidiu: <nome ou handle>

```text
<transcrição literal>
```

- Âncora externa: <URL do review do PR — review de PR é âncora por natureza>

## Gate 4 — Learning (OPCIONAL — obrigatória quando a entrega revelou padrão reutilizável)

> **Pergunta deste gate: isso deve virar regra do repositório?** O insumo é o bloco de
> aprendizado de `closeout.md`. Aprovado, quem escreve em `.ai/context/` e no `AGENTS.md` é
> `.ai/skills/artifact-retention.md`, no passo 2 da retenção — a proposta não se promove
> sozinha. A maioria das entregas **não** revela padrão reutilizável: abrir este gate numa
> correção de typo é a borracha de carimbo que a regra de altitude existe para evitar.

### CHK-<NNN>

- ID: CHK-<NNN>
- Gate: 4
- Obrigatório: <true | false>
- Decisão pedida: <uma frase>
- Resultado: <approved | rejected | pending>
- Data: <ISO 8601 UTC>
- Quem decidiu: <nome ou handle>

```text
<transcrição literal>
```

- Âncora externa: <URL ou identificador conferível> ou "nenhuma"

## Limites desta evidência (OBRIGATÓRIA)

> Texto fixo. Não editar.

A citação literal reduz a autoatestação, mas **não a elimina**: quem transcreve é o
mesmo agente que pediu a aprovação. O que torna esta aprovação verificável por um
terceiro é a **âncora externa** — ela mora fora do arquivo que o agente escreve.
Sem âncora, esta página é a palavra do avaliado sobre si mesmo.

E consolidar os registros num arquivo **não** reduz a separação dos gates: o que o
verificador lê é `human_checkpoints{}` no `delivery-state.json`, item por item, com o campo
`gate` de cada um. Uma seção deste arquivo sem o item correspondente no estado não aprova
nada, e um item no estado sem a seção aqui não tem registro para um terceiro ler.
