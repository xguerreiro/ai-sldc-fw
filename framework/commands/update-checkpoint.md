# update-checkpoint — responder a um checkpoint humano

> Documentação de superfície para o humano. A lógica está em
> `.ai/agent/delivery-router.md` (intenção "atualizar checkpoint") e em
> `.ai/skills/human-checkpoint.md`; este arquivo não decide nada.

## Quando usar

Quando **você** — o humano — vai responder a uma decisão que o agente te apresentou: um
checkpoint de **escopo e contrato** (Gate 1) ou de **decisão técnica** (Gate 2). Ver
`.ai/agent/human-gates.md`.

É o único comando deste conjunto em que o conteúdo da sua mensagem **é o artefato**. Nos
outros você pede trabalho; aqui você decide, e o agente transcreve.

## Exemplo de uso em linguagem natural

```text
aprovo CHK-001
```

```text
aprovo, mas o CSV sai por rota própria
```

```text
use a alternativa B: versionar o evento em vez de renomear o campo
```

```text
rejeito CHK-002 — não vamos mexer em autorização nesta entrega
```

O atalho `aprovo CHK-NNN` existe e é equivalente. Linguagem natural continua válida e é o
caminho principal — **inclusive uma palavra só**, se for a sua palavra.

## Comportamento esperado

- **Registra a decisão com as SUAS palavras.** `decision_quote` recebe o que você escreveu,
  não um resumo. Se você escreveu "manda", a citação é `manda`.
- **Registra a âncora externa** em `decision_ref` quando houver — comentário de issue,
  review de PR, id de run. É o que torna a aprovação conferível por um terceiro.
- **Carrega a condição para dentro da entrega.** "aprovo, mas faz o PR #42 primeiro" é
  aprovação **condicional**: a condição entra na citação e vira dependência na coluna
  `Depende de` da task afetada (ou o `status` `blocked` dela) ou follow-up registrado.
- **Grava `planning.gate1_approved = true`** quando o gate é o 1 — e esse é o **único**
  lugar do framework que escreve esse campo.
- **Abre o decision-log** (`DEC-NNN`) quando a sua resposta carrega decisão de arquitetura.
- **Transiciona só se o guard permitir**: todos os obrigatórios aprovados, com citação em
  Level 3+ e âncora em Level 5 ou quando o repositório tem `gh`.
- **Rejeição leva a `BLOCKED`**, e o agente **não** reapresenta a mesma decisão com outras
  palavras.

## O que ele não faz

- **Não decide por você.** Sem a sua resposta, o checkpoint fica `pending`, a entrega fica
  na sala de espera e o agente reporta isso. Silêncio não é aprovação — nem silêncio, nem
  "não objetou", nem timeout.
- **Não normaliza a sua fala.** "aprovado" e "aprovo, mas sem o scheduler" são decisões
  diferentes, e a segunda muda a entrega.
- **Não aprova o que você não leu.** O material de apoio do checkpoint é uma lista de
  **caminhos**, nunca o código inteiro: se a decisão depende de algo que não está ali, peça
  o artefato em vez de decidir.
- **Não responde Gate 3 nem Gate 4.** Os dois estão declarados em
  `.ai/agent/human-gates.md` e os mecanismos nascem em fases posteriores.

## Por que a citação literal, e o que ela não resolve

`status: approved` é escrito pelo mesmo agente que pediu a aprovação: sozinho, **não é
evidência de nada**. A citação literal reduz isso, porque obriga o agente a transcrever algo
que ele teria de inventar inteiro — e **não** elimina, porque quem transcreve continua sendo
o avaliado.

O que torna a aprovação verificável por um terceiro é a **âncora externa**. Sem ela, o
checkpoint é a palavra do avaliado sobre si mesmo — e isso fica escrito no próprio artefato,
em vez de disfarçado. Ver `docs/decisions/DEC-005-aprovacao-verificavel.md` no repositório
do framework.
