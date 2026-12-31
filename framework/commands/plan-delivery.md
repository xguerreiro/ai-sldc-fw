# plan-delivery — planejar uma entrega Level 3

> Documentação de superfície para o humano. A lógica está em
> `.ai/agent/delivery-router.md` e nas skills que ele carrega; este arquivo não decide nada.

## Quando usar

Quando a mudança **introduz caso de uso novo**, **atravessa várias camadas num módulo** ou
é pequena mas **toca schema, auth, dado sensível ou contrato** — isto é,
quando a classificação deu Level 3 — e você quer o planejamento antes de qualquer código.

Para mudança Level 1 ou 2, use `start-change`: planejar ali produz artefato que não reduz
risco, e isso é proibido.

## Exemplo de uso em linguagem natural

```text
Planeje a exportação de campanhas em CSV: endpoint novo, leitura no repository e um
serializador. Level 3.
```

```text
Preciso reagendar o disparo com backoff quando o broker cair. Isso atravessa o consumidor
e o scheduler.
```

O atalho `planejar entrega` existe e é equivalente. Linguagem natural continua válida e é o
caminho principal.

## Comportamento esperado

- **Seleciona os artefatos** com `.ai/skills/artifact-selection.md` e devolve **duas**
  listas: o que será gerado e o que **não** será, com o motivo de cada omissão em uma linha.
- **Clarifica** com `.ai/skills/delivery-clarification.md`: pergunta, em **uma** mensagem
  numerada, **só** o que muda contrato, regra de negócio, risco, rollout/rollback ou divisão
  — cada pergunta com o default que será assumido sem resposta. O resto vira **premissa
  explícita**.
- **Escreve a spec** com `.ai/skills/spec-planning.md`: requisitos com `REQ-NNN` único em
  EARS, critérios de aceite `Dado`/`Quando`/`Então`, premissas, fora de escopo não vazio e
  rastreabilidade sem REQ órfão nem task fantasma. Teto de 40 linhas.
- **Havendo contrato**, roda `.ai/skills/contract-check.md`: superfície afetada, antes ×
  depois, consumidores encontrados **por busca executada e registrada**, e classificação
  `aditiva | compatível | breaking`.
- **Não implementa nada.** Modo Planner e modo Implementer não se misturam na mesma passada.
- **Em Level 4 ou 5 não para**: não existe parada por nível (`.ai/agent/delivery-router.md`).
  O planejamento segue em `plan-l4`, que soma os blocos de design, mapa e estratégia de PRs
  e, quando a entrega é operacional, o rollback.

## Onde isto para, e como sai de lá

Entrega Level 3 **com mudança de contrato** não avança de `PLANNING` para `TASKING` sem
`planning.gate1_approved = true` no estado. Ela entra na **sala de espera**
(`WAITING_HUMAN_CHECKPOINT`) — e, havendo checkpoint obrigatório pendente, esse é o **único**
ramo válido.

A parada é por **decisão humana pendente**, não por artefato ausente: o planejamento está em
disco e pronto. O comando abre o checkpoint do **Gate 1** e te apresenta a pergunta com as
opções e o material de apoio. Responda e ele registra — com as **suas palavras**, não com um
resumo delas. Ver `update-checkpoint`.

A saída que **não** existe é escrever `true` no campo para destravar: é o avaliado aprovando
o próprio gate, e a regra `gate1-written-by-checkpoint` reprova.

Entrega Level 3 **sem** mudança de contrato segue normalmente até o fatiamento.
