# GUIA — declarei uma intenção, e daí?

> **Carregamento:** este arquivo e os outros dois de `.ai/docs/` **não** são carregados por
> padrão em nenhuma intenção. Eles são lidos quando um humano pergunta como o framework
> opera. Ver `.ai/agent/context-loading-policy.md`, seção "Nunca carregar por padrão".
>
> **Modo global:** se a instalação é global, o payload não está em `.ai/`. Leia toda
> referência `.ai/<p>` deste arquivo como `<raiz-global>/<p>`, onde a raiz está declarada no
> bloco gerenciado do seu `AGENTS.md`. `.ai/context/`, `.ai/deliveries/` e
> `.ai/skills/local/` continuam no repositório, nos dois modos.

Este guia é o fluxo **do ponto de vista de quem usa**. Não é a especificação: a
especificação são os arquivos de `.ai/agent/` e `.ai/skills/`, e cada seção aqui aponta o
arquivo que decide.

## O que acontece antes de qualquer coisa

Você escreve em linguagem natural. Não escolhe skill, comando nem modo — quem precisa saber
o nome do artefato para pedir uma mudança não usa o framework, contorna.

O agente faz três coisas, nesta ordem, e **antes** de abrir um arquivo de código:

1. **Roteia pela intenção** — `.ai/agent/delivery-router.md` decide qual etapa começa.
2. **Carrega o mínimo** — `.ai/agent/context-loading-policy.md` decide o que ler.
3. **Classifica tamanho e risco** — `.ai/agent/level-policy.md` é a fonte única dos níveis
   e do orçamento de diff.

Só depois ele pergunta — e **só** as lacunas que mudam contrato, regra de negócio, risco,
rollout/rollback ou divisão do trabalho. Pergunta que não muda nenhuma dessas cinco coisas
é cerimônia.

**Se a sua mensagem não corresponde a nenhuma intenção**, o agente não improvisa: ele para e
te apresenta a rota mais próxima, o que ficaria descoberto se ela fosse usada, e a opção de
conduzir fora do framework. A decisão é sua.

## Um caminho por nível

A classificação sai do passo 3. O que esperar depende dela, e **só** dela.

### Level 1 — trivial, local, reversível, sem contrato

**O que esperar:** um resumo da mudança e **nenhum artefato**. Nem classificação escrita,
nem tabela de fatias, nem relatório, nem diretório de entrega.

"Corrigir typo em mensagem de log" produz um resumo e nada mais. Se você vê um diretório
`.ai/deliveries/` nascer para um typo, o framework está sendo mal aplicado — e isso tem
nome: cerimônia. Reporte.

### Level 2 — pequeno, uma camada, teste claro

**O que esperar:** classificação escrita com a linha de fatia, implementação, verificação e
a seção de verificação da task. Estado da entrega é **opcional** neste nível, e o baseline da verificação
vive no resumo da mudança.

**A partir daqui a revisão roda sempre**, num sub-agente novo, com um prompt fixo: o seu
pedido literal, o plano e o diff, sem resumo de quem implementou. Só é achado o que uma
sonda confirmou; o resto é nota. Há uma passada de correção e nenhuma segunda revisão.
`independent` sem âncora verificável é **erro**; `self_reviewed` é **aviso** — declarar a
verdade nunca custa mais que declarar independência que não houve.

### Level 3 — caso de uso novo, várias camadas num módulo, ou mudança pequena que toca schema, auth, dado sensível ou contrato

**O que esperar:** o planejamento aparece, **em etapas** — clarificação, spec, contract
check se a mudança tocar contrato, fatiamento em tasks. O estado da entrega passa a ser
obrigatório (`.ai/deliveries/<delivery-id>/delivery-state.json`).

**Onde você entra:** o **Gate 1**. Tocando contrato, o agente para em
`WAITING_HUMAN_CHECKPOINT` e te apresenta a pergunta que o contract check preparou. Ele
**não** escreve `true` no campo para destravar — se fizesse, o lint acusaria
(`gate1-written-by-checkpoint`).

**Porta de mão única dispara a lente de spec**, em qualquer nível: contrato, schema,
dependência nova ou escrita em terceiro. Ela roda **antes** do Gate 1, porque requisito ruim
que passa custa a **entrega inteira** e código ruim que passa custa **um PR**. A spec traz
também `Nunca pode acontecer` e `Comportamento externo`; uma linha `assumido` ali bloqueia a
aprovação.

### Level 4 — mais de um módulo, workflow com estado durável, várias fases ou PRs, ou gatilho de escalada

**O que esperar:** tudo do Level 3, mais design curto, mapa da entrega, estratégia de PRs e
plano de rollback quando a entrega é operacional.

### Level 5 — a mudança muda o risco: quem pode o quê, pagamento, dado sensível novo, compliance, migração sem volta, concorrência irreversível

**O que esperar:** tudo do Level 4, mais a **revisão de risco** e a aprovação humana
**ancorada** — id de issue, PR ou run verificável, não paráfrase.

E o orçamento de diff passa a exigir **justificativa escrita** acima de um limiar — o número
é de `.ai/agent/level-policy.md`, que é a fonte única dele. **Este guia não repete número
nenhum da tabela de níveis**, de propósito: o segundo lugar que declara um contrato é sempre
o que fica velho.

## A escalada acontece por operação, não por tamanho

Uma entrega abaixo de Level 4 **sobe** para 4 se envolver scheduler novo que escreve,
claim/lock/idempotência, evento ou consumidor novo, escrita não idempotente que retry
repete, entidade presa em estado intermediário, migração sensível ou rollback que exige ação
manual além do redeploy. Nada disso é sobre quantas linhas mudam. A lista com as definições
está em `.ai/agent/level-policy.md`, seção "Escalada por operação".

## Como a entrega termina

O fechamento (`CLOSEOUT` → `DONE`) faz três coisas, e a **ordem** é guard:

1. **Consolida o durável** antes de remover qualquer coisa — decisão em `docs/decisions/`,
   padrão em `.ai/context/`, regra operacional no bloco local do `AGENTS.md`.
2. **Grava o registro de auditoria** em `.ai/deliveries/_archive/<id>-audit.json`.
3. **Só então** remove o transitório. A remoção é irreversível, e o registro é a única coisa
   que sobrevive a ela.

**`nenhum` é resposta válida nas três, e é a mais comum.** Inventar um aprendizado para não
deixar seção vazia é pior que não aprender nada: um padrão colhido de uma amostra de **um**,
escrito em `.ai/context/`, passa a ser replicado por few-shot em toda mudança seguinte.

**Dívida obrigatória sem âncora externa NÃO fecha a entrega.** Ela vai para
`BLOCKED_BY_REQUIRED_FOLLOW_UP`, e **parar é o resultado correto**.

## O que você pode perguntar a qualquer momento

| Pergunta | O que acontece |
|---|---|
| "onde paramos?" | a rota carrega **só** o estado e, no máximo, o único artefato que `next_action` aponta |
| "como estão as métricas?" | leitura **só** do arquivo morto; entrega em andamento não entra |
| "atualiza o framework" | o agente te **apresenta o comando** e não o executa — ver `.ai/skills/framework-upgrade.md` |

## Por que o agente para em vez de continuar

Duas paradas são projeto, não defeito:

- **gate pendente** — o artefato existe e está pronto; falta a sua decisão;
- **conflito entre fontes** — duas regras discordam, e escolher sozinho seria pior.

A forma da primeira está em `.ai/agent/delivery-router.md`, seção "Parada por gate
pendente".

## E se algo der errado

`.ai/docs/PROBLEMAS.md`, por sintoma. A primeira entrada dele é a mais importante: **"o
agente quer pular um gate"**.
