# exemplar-l4-completo — uma entrega Level 4 inteira, de `NEW` a `DONE`

> **Narrativa, não artefato.** Este arquivo explica o exemplar; ele não é lido por regra
> nenhuma, e não é instalado em repositório filho (ver `MANIFEST.md`, "Exclusões dentro do
> payload"). Os artefatos são os arquivos de `.ai/deliveries/`.

Este diretório é um fragmento de repositório filho com **uma entrega fictícia completa e
conforme**: `FEATURE-001`, Level 4, risco alto, operacional. Ela atravessa a cadeia inteira
— `NEW → DONE` — e produz **todos** os artefatos que os guards ativos exigem, incluindo o
fechamento: closeout, com o bloco de aprendizado dentro, e registro de auditoria no arquivo
morto.

São **9 arquivos** no diretório da entrega e **2** no arquivo morto. Até a `v1.1.0` eram 19 e
2, e a `v2.0.0` consolidou os 19 em 9 **sem remover nenhuma seção** — o que mudou é o arquivo
em que cada seção mora. Este exemplar é a medição disso, e não a estimativa: a tabela mais
abaixo diz quais blocos vivem em qual arquivo. Ver
`docs/decisions/DEC-010-consolidacao-de-artefatos-de-entrega.md`.

## Por que ele existe, e por que ele é verificado

O exemplar é a **terceira peça** da regra de ouro do framework: executor real, caso
falsificante e exemplar conforme. E é a peça que apodrece em silêncio, porque ninguém a
executa — **exemplar não-conforme ensina o erro por few-shot**. Um artefato legítimo com
uma seção errada é mostrado a cada agente que vai preencher o seu, e o erro se replica com
a autoridade de um exemplo oficial.

Daí os dois executores que o leem, e a divisão entre eles:

| Executor | Pergunta que ele responde |
|---|---|
| `framework/lint/check-examples.sh` | o exemplar é **conforme** em severidade `erro`, sem a tolerância que uma entrega em voo tem? Todo template de artefato de guard tem exemplar? As regras de contexto valem aqui? |
| `checks/walking-skeleton.sh` | a **composição** da máquina de estados se sustenta? Cada guard `[ativo]` atravessado pela cadeia é respeitado neste ponto dela? |

Os dois estão na CI.

## Ele SUBSTITUIU o esqueleto ambulante

Até a `v0.8.0`, a composição da máquina de estados era provada por um fixture descartável
em `fixtures/walking-skeleton/`: uma entrega sintética com **stand-ins** nos estágios que
ainda não existiam, cada um com o prefixo literal `stub-` e uma data de morte declarada.

A `v0.9.0` entregou o último estágio que faltava — o fechamento — e com ele o esqueleto
cumpriu a função: **`fixtures/walking-skeleton/` foi DELETADO**, e o executor de composição
passou a apontar para cá.

O motivo é o de sempre neste framework: **esqueleto que sobrevive ao exemplar real vira
segunda fonte de verdade** sobre a mesma coisa, e duas fontes sobre o mesmo contrato
driftam. A diferença entre os dois não é de qualidade — é de natureza. O esqueleto tinha
stand-ins **sem trava**; aqui todo artefato é real, nasce do template do payload, e passa o
lint em severidade `erro`.

## A entrega

**`FEATURE-001` — scheduler de disparo de campanhas com retentativa idempotente.**

Level 4 por **escalada por operação**: scheduler novo, retentativa, risco de duplicidade.
`planning.is_operational: true`, e com ele o plano de rollback é obrigatório. Toca contrato
(tabela nova de claim), então o Gate 1 é obrigatório; envolve concorrência, então o Gate 2
também.

A decisão técnica que o `CHK-002` registra é a que o design existe para fazer: **claim por
janela de minuto no banco** em vez de lock distribuído. E ela carrega a troca declarada no
caminho de falha do design — **perder um disparo é preferível a duplicar um** —, que é
exatamente o tipo de escolha que não aparece no diff e aparece em produção.

## O que tem aqui

| Arquivo | O que é |
|---|---|
| `.ai/deliveries/FEATURE-001/delivery-state.json` | o estado, com a cadeia `NEW → DONE` e os blocos de fechamento |
| `.ai/deliveries/FEATURE-001/intake.md` | os arquivos realmente afetados e os padrões aplicáveis |
| `.ai/deliveries/FEATURE-001/planning.md` | **cinco blocos num arquivo:** spec (quatro requisitos, três funcionais e um não funcional, `REQ-101`), contrato (a busca de consumidores **executada**, com o comando declarado), design (o fluxo, o caminho de falha e a troca aceita), mapa (fases, checkpoints e critério de conclusão) e PRs (um PR, com o que o torna revisável sozinho) |
| `.ai/deliveries/FEATURE-001/safety.md` | **dois blocos num arquivo:** revisão de risco (superfície, autorização, abuso e o **veredito**) e rollback (desligar antes de reverter, e a validação **exercitada**) |
| `.ai/deliveries/FEATURE-001/task-card-TASK-001.md` | a fronteira da task, com o checklist de DoR coerente com o estado |
| `.ai/deliveries/FEATURE-001/implementation-report-TASK-001.md` | planejado × real, e o baseline |
| `.ai/deliveries/FEATURE-001/approvals.md` | **uma seção por gate:** Gate 1 (escopo e contrato), Gate 2 (decisão técnica) e Gate 3 (merge), cada um com citação literal **e** âncora externa |
| `.ai/deliveries/FEATURE-001/review-record-PR-001.md` | **três partes num arquivo:** o que o PR garante e o que ele **NÃO** garante, a triagem `independent` com a âncora do run, e o diff conferido contra o combinado |
| `.ai/deliveries/FEATURE-001/closeout.md` | o fechamento, com o conhecimento durável respondido — e o bloco de aprendizado dentro: um padrão com evidência e destino, e o débito como **proposta** |
| `.ai/deliveries/_archive/FEATURE-001-audit.json` | o arquivo morto: transições, métricas com `sources`, follow-ups |
| `.ai/deliveries/_archive/FEATURE-001-closeout.md` | a cópia do closeout que sobrevive à retenção |
| `.ai/context/arquitetura.md` | dois padrões estabelecidos e um débito reconhecido com alternativa |
| `AGENTS.md` | o bloco gerenciado curto e as seções locais **preenchidas** |
| `src/`, `tests/` | o código que as evidências citam. Toda `caminho:linha` deste exemplar resolve |

## Três coisas que este exemplar ensina, e que um template vazio não ensina

**1. `nenhum` é resposta.** A seção de conhecimento durável do closeout responde os três
itens, e duas das três respostas poderiam ser `nenhuma` sem nenhuma perda. O bloco de
aprendizado tem um padrão porque a entrega produziu um de verdade; a maioria das entregas
não produz, e `nenhum` ali é a resposta **esperada**.

**2. Dívida obrigatória fecha a entrega de um jeito só.** O `FU-002` é
`required_before_closeout: true`, e por isso `final_status` é
`closed_with_required_follow_up_tracked` — não `closed`. O que autoriza o fechamento é o
`backlog_ref: "#119"`, uma âncora **externa**. Sem ela a entrega iria para
`blocked_by_required_follow_up`, e parar seria o resultado correto.

**3. O que NÃO é garantido está escrito.** A parte de descrição do `review-record` declara
que uma janela pode ser perdida, e a parte de triagem repete isso na seção de risco
operacional em vez de registrá-lo como achado — porque é a escolha declarada no bloco de
design, não um defeito do diff.
Todo PR deixa algo de fora; o que não foi declarado como fora de garantia é lido como
**garantido**.

## Tudo aqui é sintético, e as âncoras também

A `FEATURE-001` nunca existiu, e o repositório das URLs de âncora não existe. O que os
executores exercem é o **formato** da âncora, que é o que as regras aferem; conferir a
referência do outro lado exigiria rede dentro de um gate.

A exceção é a camada 2b de `framework/metrics/verify.sh`, que **confere a existência da
issue** — e, para este exemplar, ela roda contra um **oráculo declarado**
(`fixtures/oracles/issue-oracle.sh`, com lista fechada). O `verify.sh` imprime a
substituição do oráculo no veredito da camada, em toda execução: oráculo substituído e não
dito seria a via de evasão; oráculo substituído e dito é um fixture.

## Estados visitados pela cadeia

`NEW` · `DISCOVERY` · `CLASSIFIED` · `PLANNING` · `WAITING_HUMAN_CHECKPOINT` · `TASKING` ·
`READY_FOR_IMPLEMENTATION` · `IMPLEMENTING_TASK` · `VERIFYING_TASK` · `PREPARING_PR` ·
`REVIEWING_PR` · `WAITING_HUMAN_REVIEW` · `MERGED_OR_ACCEPTED` · `CLOSEOUT` · `DONE`

## Ramos alternativos não exercitados

Linhas lidas por `checks/walking-skeleton.sh`, passo 2. Estado nem visitado nem justificado
aqui é **FAIL**.

- ramo alternativo não exercitado: BLOCKED — bloqueio que o framework não modela (decisão de produto, dependência externa, indisponibilidade de quem aprova). A entrada é por decisão humana registrada e a saída é manual, de qualquer ponto da cadeia: não há caminho feliz que o atravesse.
- ramo alternativo não exercitado: BLOCKED_BY_REGRESSION — exige regressão detectada na verificação, isto é, falha ausente do baseline capturado antes. A cadeia deste exemplar é um caminho feliz; forjar a regressão aqui exigiria forjar o baseline, e baseline forjado é exatamente o que o framework existe para não aceitar.
- ramo alternativo não exercitado: BLOCKED_BY_REQUIRED_FOLLOW_UP — a condição de entrada é follow-up obrigatório **sem** âncora externa, e o `FU-002` desta entrega ganhou a âncora no closeout. Visitar o estado exigiria escrever um `backlog_ref` apontando para issue inexistente, que é a dívida decorativa que esta versão existe para proibir — e o exemplar passaria a ensinar por few-shot exatamente o que `backlog-ref-verifiable` reprova. O ramo tem caso falsificante em `fixtures/metrics-layers/`, onde a referência pode ser sintética sem se apresentar como travessia conforme.
