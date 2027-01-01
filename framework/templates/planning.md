# Planejamento — <título da entrega>

> **Nome do arquivo da instância: `planning.md`**, dentro de
> `.ai/deliveries/<delivery-id>/`.
> O nome é contrato, não preferência: o verificador encontra este artefato por nome, e
> encontra cada parte dele **por seção**. Instância fora do padrão existe em disco e é
> **invisível ao lint** — artefato presente e governança ausente.
>
> **Como usar este template.** Toda seção está marcada `(OBRIGATÓRIA)` ou
> `(OPCIONAL — <condição que a torna obrigatória>)`. **Seção opcional não aplicável é
> deletada**, nunca preenchida com `N/A`.
>
> **Esta nota de uso, e toda nota em citação (`>`) deste arquivo, é deletada no artefato
> preenchido.**
>
> **O arquivo abre com o BLOCO DE CLASSIFICAÇÃO** — de `Nível e risco` a `Resíduos
> encontrados`. Do Level 3 em diante é ali que moram a classificação e a evidência do
> discovery; no Level 2 as mesmas quatro primeiras seções vivem no `intake.md`, que é o único
> artefato daquele nível. **Regra absoluta do bloco:** toda afirmação sobre o repositório cita
> caminho de arquivo real.
>
> **O nível decide quais seções existem, e isso é o oposto de cerimônia.** Em Level 3 as
> seções de classificação, de spec e a de fatias são obrigatórias, as de contrato só existem se a mudança tocar contrato, e
> as de design, mapa e PRs são **deletadas** — elas são Level 4 e acima. Um Level 3 que
> preenche as 45 seções `##` deste template não é um Level 3 cuidadoso: é um Level 4 não
> classificado. Fonte única dos níveis: `.ai/agent/level-policy.md`.
>
> **O mesmo gatilho decide o que se LÊ deste template**: seção de contrato só com contrato,
> seção de Level 4 e 5 só em Level 4 e 5. Qual etapa lê qual seção:
> `.ai/agent/context-loading-policy.md`. O artefato não muda.
>
> **Teto de 40 linhas para o BLOCO DE SPEC** — as seções `Objetivo e problema`,
> `Requisitos funcionais`, `Requisitos não funcionais`, `Critérios de aceite`,
> `Fora de escopo` e `Rastreabilidade`, somadas. Spec que não cabe em 40 linhas é sinal de
> Level 4. O teto é do bloco e não do arquivo: num arquivo consolidado, teto de arquivo
> mediria o design e o mapa junto com a spec, e o aviso passaria a morder toda entrega
> Level 4 legítima. A regra que o lê é `spec-line-budget`. As seções `Nunca pode
> acontecer` e `Comportamento externo` ficam **fora** do teto: contar risco declarado no
> teto ensinaria a declarar menos risco para caber.
>
> **Teto de 60 linhas para o BLOCO DE DESIGN** — as seções `Abordagem escolhida`,
> `Alternativas descartadas`, `Fluxo`, `Estado e concorrência` e `Observabilidade`. Design
> que não cabe em 60 linhas indica entrega que deveria ser fatiada. **Limite declarado:
> este teto não tem executor** — nenhuma regra o verifica, e ele não é citável como gate.
>
> **OITO SKILLS ESCREVEM ESTE ARQUIVO, cada uma o SEU bloco.** `.ai/skills/change-classification.md`
> e `.ai/skills/context-discovery.md` escrevem o bloco de classificação,
> `.ai/skills/spec-planning.md` o bloco de spec e a reclassificação após a spec, `.ai/skills/task-slicing.md` a tabela de fatias,
> `.ai/skills/verification.md` as seções de verificação, `.ai/skills/contract-check.md` o
> de contrato, `.ai/skills/delivery-map.md` o de mapa, `.ai/skills/pr-strategy.md` o de PRs, e o modo
> Planner o de design. A regra de escrita é **uma**, e vale para todas:
>
> **Escreva a SUA seção e nunca reescreva as das outras.** Quem chega depois **lê o arquivo
> inteiro**, insere ou substitui as seções do seu bloco e preserva o resto, byte a byte.
> Reescrever o arquivo a partir do template apaga o trabalho de quem veio antes — e apaga em
> silêncio, porque o arquivo volta bem formado e plausível, que é a pior forma de perda de
> dado. É a mesma regra da escrita do estado (`.ai/agent/state-machine.md`), e pela mesma
> razão.
>
> **Limite declarado: nenhuma regra verifica isso.** Não existe trava que distinga "a seção
> nunca foi escrita" de "a seção foi escrita e depois apagada" — as duas se apresentam como
> seção ausente. O que acusa a ausência é a regra que lê aquela seção, e o que acusa o bloco
> incompleto em Level 4 é `l4-planning-artifacts`, pelos booleanos do estado.
>
> **Este arquivo consolida o que até a `v1.1.0` eram cinco:** `spec.md`,
> `contract-check.md`, `design-doc.md`, `delivery-map.md` e `pr-strategy.md`. A
> substituição e o motivo estão em
> `docs/decisions/DEC-010-consolidacao-de-artefatos-de-entrega.md` no repositório do
> framework.

## Nível e risco (OBRIGATÓRIA)

- nível: `<1 | 2 | 3 | 4 | 5>`
- risco: `<low | medium | high | critical>`
- orçamento de diff aplicável: <conforme `.ai/agent/level-policy.md` para o nível acima>

## Critérios decisivos (OBRIGATÓRIA)

Uma frase por critério que **de fato** decidiu o nível. Critério que não pesou não entra.

- escopo: <uma frase>
- camadas atravessadas: <uma frase>
- contrato: <uma frase — alguma borda pública muda? quem consome?>
- schema: <uma frase>
- segurança / dado sensível: <uma frase>
- migração: <uma frase>
- assincronia: <uma frase>
- incerteza: <uma frase — o que ficou desconhecido depois do discovery>

## Gatilhos de escalada avaliados (OBRIGATÓRIA)

Cada gatilho recebe `presente` ou `ausente`. Gatilho não avaliado é escalada não avaliada.

| Gatilho | Avaliação |
|---|---|
| scheduler novo que escreve ou dispara efeito externo | `<presente \| ausente>` |
| claim / lock / idempotência implementados pela mudança | `<presente \| ausente>` |
| evento novo ou consumidor novo | `<presente \| ausente>` |
| escrita não idempotente que retry, fila ou reprocessamento repetem | `<presente \| ausente>` |
| entidade presa em estado intermediário | `<presente \| ausente>` |
| migração sensível (dado a transformar ou lock que bloqueia escrita) | `<presente \| ausente>` |
| rollback com ação manual além do redeploy | `<presente \| ausente>` |

## O que faria o nível subir (OBRIGATÓRIA)

Lista concreta de condições que, se verdadeiras, elevariam a classificação.

- <condição>
- <condição>

## Estrutura e áreas afetadas (OBRIGATÓRIA)

Só o que a mudança toca. Uma linha por caminho real.

| Caminho | Responsabilidade | O que muda |
|---|---|---|
| `<caminho/do/arquivo.ext>` | <uma frase> | <uma frase> |

## Padrões aplicáveis com evidência (OBRIGATÓRIA)

Cada padrão com `caminho:linha`. Padrão marcado `acknowledged_debt` em `.ai/context/`
**nunca** é replicado em código novo: registre a alternativa a seguir.

| Padrão | Evidência | Status | Alternativa (se débito) |
|---|---|---|---|
| <nome> | `<caminho:linha>` | `<established \| acknowledged_debt>` | `<caminho ou —>` |

## Comandos de build, teste e lint — executados (OBRIGATÓRIA)

Comando que não rodou neste repositório **não** entra aqui. Citação não é execução.

| Comando | Exit code | Observação |
|---|---|---|
| `<comando>` | `<0 \| n>` | <uma frase: o que a execução mostrou> |

## Riscos (OBRIGATÓRIA)

- <risco> — evidência: `<caminho ou execução>`

## Desconhecidos (OBRIGATÓRIA)

O desconhecido é entregável. `nenhum` é resposta válida — e é uma afirmação forte, que só
cabe depois de procurar.

- <o que não foi possível determinar> — <o que foi procurado, e onde>

## Premissas (OBRIGATÓRIA)

Toda decisão tomada sem perguntar ao humano vira premissa escrita e contestável. `nenhuma`
é resposta válida.

- <premissa> — se falsa, impacto: <1 linha>

## Consumidores externos (OPCIONAL — obrigatória quando alguma borda pública aparece entre as áreas afetadas)

- `<caminho ou sistema consumidor>` — <como consome> — evidência: `<caminho:linha>`
- se nenhum chamador foi encontrado no repositório, **diga isso** e diga onde procurou:
  ausência de chamador local **não** é prova de ausência de consumidor.

## Decisões arquiteturais relacionadas (OPCIONAL — obrigatória quando a mudança depende de, ou contradiz, uma decisão registrada)

- `<DEC-NNN>` — <relação em uma frase> — `<caminho/do/arquivo.md>`

## Exceção de escalada (OPCIONAL — obrigatória quando a entrega ficou abaixo de L4 com gatilho de escalada já coberto e testado)

> A premissa que `escalation-operational` lê mora em `assumptions` do estado da entrega, e
> não aqui. Esta seção é a explicação para quem revisa: registre a premissa nos dois lugares.

- comportamento já coberto: <qual>
- teste que o cobre: `<caminho/do/teste.ext>`
- premissa registrada: <por que o filtro não introduz gatilho de escalada>

## Resíduos encontrados (OPCIONAL — obrigatória quando algo proibido foi encontrado, por exemplo um arquivo *.summary.md em .ai/context/)

- `<caminho>` — <por que é resíduo> — <reportado a quem>

## Objetivo e problema (OBRIGATÓRIA)

<o quê e por quê, em até 3 frases. Nunca o como.>

<o que não funciona hoje, em até 3 frases. Sem solução.>

## Requisitos funcionais (OBRIGATÓRIA)

> Formato EARS. Um requisito por linha. ID único por entrega, nunca reutilizado.
> Ubíquo:    O sistema DEVE <comportamento>
> Evento:    QUANDO <gatilho>, o sistema DEVE <comportamento>
> Estado:    ENQUANTO <estado>, o sistema DEVE <comportamento>
> Condição:  SE <condição>, ENTÃO o sistema DEVE <comportamento>
> Indesejado: SE <falha>, ENTÃO o sistema DEVE <mitigação>

- REQ-001: <requisito em EARS>
- REQ-002: <requisito em EARS>

## Requisitos não funcionais (OPCIONAL — obrigatória se houver requisito de desempenho, volume, prazo, segurança ou disponibilidade)

- REQ-101: <requisito em EARS>

## Critérios de aceite (OBRIGATÓRIA)

> Um bloco por requisito. Testável: quem lê sabe qual teste escrever.

### REQ-001
- Dado <contexto>
- Quando <ação>
- Então <resultado observável>

## Nunca pode acontecer (OBRIGATÓRIA)

> Cada item tem o **mecanismo** que o impede e o **teste que falha sem ele**, entre crases.
> Item sem mecanismo é desejo; item sem teste é mecanismo que ninguém confere
> (`spec-never-mechanism`). Sem item, escreva `nenhum` no lugar da tabela.

| Nunca | Mecanismo | Teste que falha sem ele |
|---|---|---|
| <o que não pode acontecer> | <o que o impede> | `<caminho::teste>` |

## Comportamento externo (OBRIGATÓRIA)

> O comportamento de que a entrega depende e que este repositório não controla: API de
> terceiro, biblioteca, outro serviço, banco gerido. Cada linha diz **como foi verificada**:
> `executado: `<comando>``, `lido: `<caminho:linha>``, `doc: <url>` ou `assumido`
> (`spec-external-verified`). **Linha `assumido` bloqueia a aprovação**: com a entrega
> depois de `PLANNING`, ela é achado (`spec-external-assumed`). Sem dependência externa,
> escreva `nenhum` no lugar da tabela.

| Comportamento | Como foi verificado |
|---|---|
| <o que se espera do sistema externo> | <executado: `comando` \| lido: `caminho:linha` \| doc: url \| assumido> |

## Fora de escopo (OBRIGATÓRIA)

> Não vazio. Toda entrega deixa algo de fora. As **premissas** da entrega moram em
> `intake.md`, seção `Premissas`, e não são repetidas aqui.

- <item>

## Rastreabilidade (OBRIGATÓRIA)

> Sem REQ órfão (requisito sem task) e sem task fantasma (task sem requisito).

| REQ | Task | Critério |
|---|---|---|
| REQ-001 | TASK-001 | <referência ao critério> |

## Reclassificação após a spec (OBRIGATÓRIA)

> Escrita no fim da spec, **antes do Gate 1**, pela `.ai/skills/spec-planning.md`. A
> classificação assumiu o maior nível na dúvida; aqui o nível se reavalia com a spec na mão.
> `decisão` é `mantém`, `sobe` ou `desce`, e tem de concordar com os dois níveis. O
> `nível após a spec` é o `level` do estado (`reclassification-recorded`). `motivo` tem uma
> frase por critério que mudou; `nenhum` só vale com `mantém`.
>
> **Descer exige três coisas** (`.ai/agent/level-policy.md`, "Dúvida entre dois níveis"): a
> premissa em `assumptions` do estado, nomeando o nível em que a entrega ficou
> (`reclassification-down-premise`); os booleanos de planejamento do nível de cima em
> `false`; e os blocos do nível de cima **apagados** deste arquivo (`artifact-above-level`).
> Não há L4 parcial. Subir para L4 abre o planejamento do L4 a partir daqui.

- nível na classificação: <1–5>
- nível após a spec: <1–5>
- decisão: <mantém | sobe | desce>
- motivo: <uma frase por critério que mudou, ou `nenhum`>

## Fatias (OBRIGATÓRIA)

> Uma linha por task, e a linha é a fronteira da task.
> **A linha completa é a Definition of Ready** — task sem linha, ou com célula vazia, não
> está pronta, e o lint acusa (`slice-row-exists` e as três `slice-*` de forma).
>
> - **Arquivos permitidos:** caminhos entre crases, separados por vírgula. Lista fechada:
>   sem `*`, sem `etc.`, sem "e correlatos".
> - **Fora de escopo:** o que fica de fora, em prosa curta. Nunca vazio, nunca `—`.
> - **Verificação:** o comando entre crases, executável e copiável. Pipe dentro da célula
>   é escrito `\|`.
> - **Depende de:** ids de task entre crases, ou `—`. Task sem dependência declarada aqui
>   é paralela, e paralelas precisam de arquivos disjuntos. Esta coluna é o único lugar
>   da dependência: o estado não a repete.
>
> A linha é a fonte única do objetivo, dos REQ e da dependência da task: o estado guarda
> só o `status` dela. Critérios de aceite **não** se repetem aqui: estão na spec. O
> baseline da verificação vai para o estado; o commit da fatia nomeia a task e os REQ.

| Task | Objetivo | REQ | Arquivos permitidos | Fora de escopo | Verificação | Depende de |
|---|---|---|---|---|---|---|
| TASK-001 | <uma frase> | REQ-001 | `<caminho/do/arquivo.ext>` | <o que fica de fora> | `<comando>` | — |

## Verificação — TASK-<NNN> (OBRIGATÓRIA — uma por task, escrita quando a task é verificada)

> Uma seção por task, escrita ao fim da task e antes do PR. O resto do que seria relatório
> vai na mensagem do commit da fatia. As subseções são as que o lint lê (`report-baseline` e
> `report-diff-planned-vs-real`).

### Diff planejado × diff real

| | Planejado | Real |
|---|---|---|
| arquivos | `<n>` | `<n>` |
| lista | `<caminhos>` | `<caminhos>` |

- divergência: <uma frase; `nenhuma` é resposta válida, e arquivo tocado fora do planejado
  é divergência>

### Resultado

- comando executado: `<comando>`
- exit code: `<0 | n>`

### Baseline

- exit code na árvore limpa: `<0 | n>`
- falhas pré-existentes: `<nome por nome, ou "nenhuma">`

> Sem baseline capturado **antes** da primeira alteração, nenhuma falha pode ser chamada de
> pré-existente: declare a ausência e trate toda falha como falha da mudança.

### Justificativa de estouro do orçamento (OPCIONAL — obrigatória quando os arquivos reais excedem o orçamento do nível)

- arquivos reais: `<n>` · orçamento do nível: <conforme `.ai/agent/level-policy.md`>
- por que a task não se divide: <uma frase concreta>

### Achados incidentais

O que foi notado fora do escopo e **não** foi corrigido. `nenhum` é resposta válida.

- <achado> — `<caminho:linha>` — <por que ficou fora>

## Superfície afetada (OPCIONAL — obrigatória se a mudança toca contrato)

| Tipo | Identificação | Arquivo |
|---|---|---|
| <API REST \| evento \| schema de banco \| config \| integração externa> | <rota, nome do evento, tabela> | `<caminho real>` |

## Antes × Depois (OPCIONAL — obrigatória se a mudança toca contrato)

| Campo / elemento | Antes | Depois | Natureza |
|---|---|---|---|
| <nome> | <forma atual> | <forma proposta> | <adicionado \| removido \| renomeado \| tipo alterado \| semântica alterada> |

## Consumers encontrados (OPCIONAL — obrigatória se a mudança toca contrato)

> Preenchida a partir de BUSCA EXECUTADA, não de memória.
> O comando usado é obrigatório. "nenhum" só vale acompanhado do comando que não encontrou nada.

Comando de busca executado:

```bash
<comando real, ex: rg -n "campaign.updated" --type ts>
```

| Consumer | Onde | Como usa | Impacto |
|---|---|---|---|
| <módulo/serviço/cliente> | `<caminho:linha>` | <1 frase> | <nenhum \| requer ajuste \| quebra> |

## Compatibilidade (OPCIONAL — obrigatória se a mudança toca contrato)

- Classificação: <aditiva | compatível | breaking>
- Se breaking: o que quebra e para quem — <1 frase por consumer afetado>

## Versionamento e convivência (OPCIONAL — obrigatória se a classificação for breaking)

- Estratégia: <campo opcional com default | nova versão do evento | nova rota | janela de convivência>
- Prazo de remoção do antigo: <data ou condição>

## Decisão necessária (OPCIONAL — obrigatória se houver contrato público)

- Pergunta para o Gate 1: <uma frase>
- Checkpoint: CHK-<NNN> — registrado em `approvals.md`

## Abordagem escolhida (OPCIONAL — obrigatória em Level 4 e 5)

<como, em até 5 frases. Nomeia os componentes tocados. Os caminhos reais e a natureza da
mudança de cada um estão em `intake.md`, seção `Estrutura e áreas afetadas`.>

## Alternativas descartadas (OPCIONAL — obrigatória em Level 4 e 5)

> Mínimo 1. Descarte sem motivo é escolha não analisada.

| Alternativa | Descartada porque |
|---|---|
| <nome> | <motivo em 1 linha> |

## Fluxo (OPCIONAL — obrigatória em Level 4 e 5)

```text
<sequência em texto: gatilho → passos → resultado. Inclui o caminho de falha.>
```

## Estado e concorrência (OPCIONAL — obrigatória se há scheduler, fila, lock, claim ou idempotência)

- Quem escreve o quê: <1 linha por escritor>
- Garantia de idempotência: <mecanismo>
- Comportamento sob execução concorrente: <descrição>
- Entidade pode ficar presa em estado intermediário: <não, porque … | sim, mitigado por …>

## Observabilidade (OPCIONAL — obrigatória em Level 4 e 5)

- Como se percebe que funcionou: <sinal>
- Como se percebe que falhou: <sinal>

## Fases (OPCIONAL — obrigatória em Level 4 e 5)

| Fase | Entrega observável | Tasks | Depende de |
|---|---|---|---|
| <nome> | <o que passa a funcionar> | TASK-<NNN> | <fase ou "nenhuma"> |

## Tasks paralelas (OPCIONAL — obrigatória se alguma fase tem mais de uma task simultânea)

> Tasks paralelas têm arquivos permitidos DISJUNTOS e nenhuma dependência entre si.

| Grupo | Tasks | Arquivos disjuntos conferidos |
|---|---|---|
| <nome> | TASK-<NNN>, TASK-<NNN> | <sim \| não> |

## Checkpoints (OPCIONAL — obrigatória em Level 4 e 5)

> O registro da decisão de cada checkpoint mora em `approvals.md`; esta tabela diz **onde
> no plano** cada um entra.

| Checkpoint | Gate | Antes de qual fase | Obrigatório |
|---|---|---|---|
| CHK-<NNN> | <1\|2\|3\|4> | <fase> | <true \| false> |

## Estratégia de verificação (OPCIONAL — obrigatória em Level 4 e 5)

- Por task: <comando>
- Da entrega inteira: <comando>
- Baseline capturado em: <caminho ou "ver verification_baseline no estado">

## Critério de conclusão (OPCIONAL — obrigatória em Level 4 e 5)

> O que precisa ser verdade para a entrega ser fechável. Verificável, não subjetivo.

- <critério>

## PRs planejados e ordem de merge (OPCIONAL — obrigatória em Level 4 e 5)

> A estratégia de PRs existe para que a revisão seja possível, não para organizar o
> trabalho do autor. "Dependência" exige dizer qual.

| PR | Tasks | O que torna revisável sozinho | Ordem | Por que nesta ordem |
|---|---|---|---|---|
| PR-<NNN> | TASK-<NNN> | <1 frase> | <n> | <motivo> |

## Compatibilidade entre PRs (OPCIONAL — obrigatória em Level 4 e 5)

- O repositório fica funcional entre os merges: <sim, porque … | não, e a janela é …>
- Feature flag ou caminho desligado: <mecanismo ou "não aplicável">

## Dependência externa (OPCIONAL — obrigatória se algum PR depende de outra entrega, deploy ou migração)

| PR | Depende de | Tipo |
|---|---|---|
| PR-<NNN> | <entrega, deploy, migração> | <bloqueante \| preferencial> |

## Riscos da entrega (OPCIONAL — obrigatória em Level 4 e 5)

> Uma tabela só: risco de projeto e risco de fase são o mesmo risco visto de dois ângulos,
> e duas tabelas produziam o mesmo `RISK-NNN` escrito duas vezes com mitigações diferentes.

| Risco | Fase afetada | Probabilidade | Impacto | Mitigação |
|---|---|---|---|---|
| RISK-<NNN> | <fase> | <baixa \| média \| alta> | <baixo \| médio \| alto> | <ação> |
