# DEC-011 — o contrato é a unidade versionada, e breaking que cruza repositório é proibido

- **Status:** `proposta` — **não aceita**. A seção `## Aprovação` está vazia por isso.
- **Data:** 2026-12-11
- **Versão que a implementa:** nenhuma
- **Nível de mudança:** `fundacional-aditivo` em **todas** as partes (ver
  `## Nível de mudança, por parte`)
- **Gatilho de reabertura:** registrado no `EVOLUTION.md`, seção
  *Depois da `v1.0.0` — backlog COM GATILHO*

> **Esta decisão não foi tomada.** O formato de decisão é usado porque é o que torna a opção
> contestável — opções consideradas, consequências negativas declaradas e executor nomeado.
> Enquanto o `## Status` disser `proposta`, nada aqui é citável como contrato, e nenhuma
> skill, regra ou template referencia este arquivo.
>
> **Nota de revisão.** Esta proposta foi **reescrita**. A primeira redação propunha
> *arestas declaradas entre entregas repo-locais*, em quatro camadas; ela está preservada em
> `## Opções consideradas` como opção **rejeitada**, com o motivo da rejeição. O id `DEC-011`
> **não** muda e não é reutilizado: a decisão nunca foi aceita, nada a cita além do
> `EVOLUTION.md`, e reabrir um id novo para a segunda redação de uma proposta ainda aberta
> gastaria número sem registrar decisão nenhuma.

## Contexto

A entrega é **local ao repositório**, e isso está no esquema, não na prosa: a entrega mora em
`.ai/deliveries/<delivery-id>/` dentro de um repositório, o `delivery-state.json` não tem
campo de repositório (`framework/templates/delivery-state.md`),
`framework/skills/cross-delivery-dependency.md` enumera "entregas abertas **no
repositório**", e o orçamento de diff conta arquivos por task
(`framework/agent/level-policy.md`).

Isso **não é o defeito**. É o acerto a preservar: a unidade de governança é a coisa que tem
botão de merge, e gate que não mapeia para um botão de merge é gate que ninguém impõe.

O defeito é outro, e está **declarado** em dois arquivos:
`framework/skills/contract-check.md` e `framework/skills/breaking-change-detection.md` dizem,
com as mesmas palavras, que não cobrem consumidor em **outro repositório**. A consequência,
confrontada no catálogo: `contract-consumers-evidence` exige comando de busca não-placeholder
e aceita `nenhum` acompanhado do comando que não encontrou nada — e **não diz nada sobre o
escopo da busca**. Busca executada no único repositório que o agente vê satisfaz a regra
integralmente. Verde sobre busca executada no lugar errado é pior que ausência de evidência:
ele satisfaz o gate.

E a seção que existe para conter isso — `## Consumidores externos` de
`framework/templates/planning.md`, que já instrui "se nenhum chamador foi encontrado no
repositório, **diga isso** e diga onde procurou" — **não é lida por nenhuma das 86 regras**.
É instrução sem executor.

O que a operação com vários repositórios acrescenta não é dificuldade de descobrir o
consumidor. É a **ordem**: quem mergeia antes, quem faz deploy antes, e o que acontece com
quem ainda não adotou. Essa é a parte que custa, e é a parte que esta proposta ataca — não
verificando a coordenação, mas removendo a necessidade dela.

## Decisão proposta

**Governe o contrato, não a topologia.** Em três partes, nenhuma delas criando nível acima
da entrega, estado global ou máquina de estados cross-repo.

### Parte 1 — o contrato sai de dentro dos consumidores

O contrato — schema de evento, rota, tipo compartilhado — passa a ter **dono e versão**,
publicado como pacote ou registry, fora dos repositórios que o consomem.

A consequência é que mudar contrato vira uma **entrega local ao repositório do contrato**,
com spec, contract-check, Gate 1, Gate 2 e revisão de risco: a máquina que já existe,
inalterada, num repositório com botão de merge. E cada consumidor passa a ter uma entrega
ordinária — "adotar a versão X" — igualmente local.

"Consumidor em outro repositório" deixa de ser pergunta de busca e passa a ser **resolução de
dependência**, que já é fail-closed na CI de cada consumidor: ou a versão casa, ou o build
quebra. A aresta não é verificada; ela é tornada impossível de errar em silêncio.

**Esta parte não é decisão do framework.** Publicar o contrato é decisão de arquitetura do
time. O framework pode exigir a declaração (parte 3) e pode proibir o atalho (parte 2) sem
ela — as partes 2 e 3 valem sozinhas, com menos força.

### Parte 2 — breaking que cruza fronteira de repositório não é classificação válida

O único caminho legítimo passa a ser **expand → migrate → contract**: acrescente a forma nova
compatível, migre os consumidores, remova a antiga depois.

Com isso **qualquer ordem de merge funciona** — e isso é estritamente melhor que derivar a
ordem, porque não há ordem a derivar.

O framework já tem as peças, inclusive o vocabulário:

- `framework/templates/planning.md` já traz `## Versionamento e convivência`, obrigatória
  quando a classificação é `breaking`, com `Estratégia: campo opcional com default | nova
  versão do evento | nova rota | janela de convivência` e `Prazo de remoção do antigo`. Isso
  **é** expand/contract escrito no template;
- `contract-breaking-versioning` já reprova `breaking` sem essa seção preenchida;
- a fase de remoção tem onde morar: `follow_ups` com `required_before_closeout: true`;
- e a cobrança já existe e é dura: `state-closed-followup` **proíbe** fechar a entrega com
  follow-up obrigatório em `open`, `followup-tracked-ref` exige `backlog_ref` não-placeholder,
  e `backlog-ref-verifiable` — executado por `metrics/verify.sh` — confere que a **issue
  existe**, nomeando o número quando não existe;
- e já existe o estado de parada: `BLOCKED_BY_REQUIRED_FOLLOW_UP`.

O que falta é **uma regra de classificação**: `breaking` cuja superfície cruza fronteira de
repositório exige a seção de convivência **e** um follow-up `required_before_closeout` para a
remoção. Os quatro mecanismos de cobrança já estão em produção.

### Parte 3 — cada repositório declara o que publica e o que consome, e verifica a própria declaração

Um arquivo em `.ai/context/` por repositório: contratos que **publico**, com versão, e
contratos que **consumo**, com a versão fixada.

O movimento que torna isso barato é **verificação local, agregação opcional**: a CI de cada
repositório confere só a **própria** declaração contra o **próprio** código — "declaro
publicar X na versão v; o código publica isso?". Check single-repo, fixture single-repo,
nenhuma CI cruzada, nenhuma árvore de repositório adicional em `fixtures/`.

A visão cruzada — "alguém ainda fixa a versão velha?" — é **leitura** sobre declarações,
feita por quem quiser, e **nunca é gate**. É honesta porque o check local jamais afirmou
cobertura cruzada.

### O escape, declarado

**Proibição sem porta é a cerimônia que faz o time contornar o framework.** Breaking cruzado
continua possível, por **reclassificação em Gate 2**, com a janela de convivência declarada e
o follow-up obrigatório de remoção aberto. O que deixa de existir é o breaking cruzado
**silencioso** — aquele que passa porque a busca rodou no repositório errado.

É a mesma forma de escape que `framework/agent/level-policy.md` já usa para estouro de
orçamento de diff: não é proibido, é **sinal**, e há duas saídas legítimas nomeadas.

### O que esta decisão NÃO propõe

- nível "programa" ou "épico" acima da entrega, nem estado global, nem máquina de estados
  cross-repo;
- artefato de arquitetura macro mantido ao longo da execução;
- orquestrador de agentes dentro do framework — **o framework governa, o harness escalona**;
- qualquer regra sem `executado_por`: pelos checks 5 e 6 de
  `framework/lint/validate-source.sh`, regra `severity: erro` sem executor é recusada, e é
  essa recusa que impede a proposta de virar aparência de governança;
- qualquer check que precise de dois repositórios presentes para rodar.

## Nível de mudança, por parte

| Parte | Nível | Por quê |
|---|---|---|
| 1 — contrato versionado | `fundacional-aditivo` | dois campos opcionais com default seguro (a versão de contrato que a entrega adota; o checkpoint que aprovou a forma). `DEC-004` |
| 2 — breaking cruzado proibido | `fundacional-aditivo` | **guard novo**, que o `EVOLUTION.md` lista explicitamente como aditivo. Nenhuma condição de gate existente muda: Gate 1 e Gate 2 continuam com a mesma condição, e o escape usa o Gate 2 como ele já é |
| 3 — declaração publico/consumo | `fundacional-aditivo` | tema novo em `.ai/context/`, regra nova de artefato |

**Nenhuma parte custa bump MAIOR**, e essa é uma diferença de substância em relação à opção
rejeitada: ela tinha uma camada `fundacional` porque alterava **como** a condição de um gate
existente era satisfeita.

Consequência de vocabulário, declarada: regra nova nasce `classe: contrato_novo`, e
`contrato_novo` com executor nasce `severity: erro` — a rampa de `DEC-002` é para regra
**portada**, não para regra nova. Logo a parte 2 **morde na primeira entrega**, inclusive em
repositório filho que já tenha entrega aberta classificada `breaking` cruzando repositório.
Isso está em `## Consequências`.

## Opções consideradas

| Opção | Rejeitada porque |
|---|---|
| **arestas declaradas entre entregas repo-locais, em quatro camadas** (admissão, aresta com executor nos dois repositórios, economia de gate, métrica de escape) — a primeira redação desta proposta | o custo dominante não era a lógica do check: era o **aparato**. Exigia fixture com **duas árvores** de repositório (hoje todo fixture é single-repo), CI com os dois checkouts e token cruzado, e uma camada `fundacional` com bump MAIOR. E entregava **detecção depois do fato**: a métrica de escape de aresta só mede quando o breaking já aconteceu. Esta proposta troca verificação por **estrutura** — expand/contract torna a ordem irrelevante, e resolução de dependência torna a aresta impossível de errar em silêncio — com todo check rodando em um repositório só |
| **nível "programa" acima da entrega, com estado próprio** | unidade de governança sem botão de merge: nenhum gate dela é imponível, e o estado dela diverge do estado das entregas sem nada acusando |
| **documento de arquitetura macro mantido durante a execução** | é o artefato que nasce verdadeiro e diverge na segunda semana. Contradiz a regra absoluta de `artifact-selection`: artefato que não reduz risco nem responde decisão é proibido |
| **orquestrador de agentes dentro do framework** | confunde governar com escalonar, e acopla o framework à plataforma de agente do momento |
| **delegar tudo a registry e pipeline, sem mudar o framework** | é a opção mais defensável, e perde a única coisa que o framework tem e o registry não: a ligação entre a versão do contrato e o **gate humano** que aprovou a forma, com citação literal e âncora. A parte 1 incorpora o registry em vez de competir com ele |
| **aceitar o limite atual e não fazer nada** | mantém `contract-consumers-evidence` verde sobre busca executada no repositório errado, e mantém a seção `Consumidores externos` do `planning.md` como instrução sem executor |
| **consolidar os repositórios (monorepo)** | é a governança multi-repo mais barata que existe e **elimina** o problema em vez de governá-lo. Está aqui porque precisa ser descartada por escolha, não por esquecimento — mas é decisão de arquitetura e de organização, fora do alcance de uma decisão do framework |

## Consequências

Positivas:

- **nenhum check precisa de dois repositórios presentes.** O aparato de fixture com duas
  árvores — o custo dominante da opção rejeitada — deixa de ser necessário;
- **a ordem de merge deixa de existir como problema**, em vez de passar a ser derivada;
- **o breaking cruzado silencioso deixa de ser declarável**, em vez de ser detectado depois
  por métrica;
- **nenhum bump MAIOR**, portanto nenhuma migração de estado e nenhuma reescrita em
  repositório filho: `DEC-003` item 6 e `DEC-004` continuam valendo sem exceção;
- a proposta **funciona igual em monorepo e em multi-repo**, porque governa o contrato e não a
  topologia — o framework deixa de precisar de opinião sobre a topologia do time;
- a seção `Consumidores externos` do `planning.md` ganha executor, e o escopo da busca passa a
  ser declarado em vez de presumido completo.

Negativas, e declaradas:

- **a parte 1 depende de decisão que não é do framework.** Se o time não publicar o contrato,
  sobram as partes 2 e 3, com menos força: a proibição vale, mas a verificação volta a
  depender de declaração em vez de resolução de dependência;
- **"ninguém consome Y" continua não verificável localmente.** A parte 3 verifica o que eu
  declaro **publicar** contra o meu código; ausência de consumidor em outro repositório
  continua sendo **desconhecido declarado**, nunca verde. Este é o limite movido de lugar, não
  resolvido, e precisa continuar declarado;
- **expand/contract tem preço real:** duas formas convivendo durante a janela, pagas no código
  do produtor. É a troca central desta proposta, e ela é consciente;
- **a parte 2 morde na primeira entrega**, porque regra nova nasce `erro`. Repositório filho
  com entrega aberta classificada `breaking` cruzando repositório passa a ter achado. A saída
  é a reclassificação por Gate 2 prevista no escape — e o custo de transição precisa ser
  conhecido antes de aceitar esta decisão, não depois;
- **a visão global da iniciativa é abandonada de propósito.** Não existe artefato dizendo
  "estas N entregas são a mesma coisa". O valor daquilo era coordenação, e expand/contract
  tirou a coordenação da mesa; o que sobra é problema de tracker, não de governança. Quem
  quiser a visão vai procurá-la fora do framework, e isso está sendo escolhido aqui.

## Como a decisão seria verificada

Nenhuma linha desta tabela existe hoje. Ela é o que a proposta se compromete a construir, e
é o que a torna recusável: parte cujo executor não couber aqui não sobe. **Todas rodam em um
repositório só.**

| O que | Executor que teria de existir |
|---|---|
| `breaking` cruzando fronteira de repositório exige convivência **e** follow-up obrigatório de remoção | regra nova de artefato, motor `check-artifacts.py`, com falsificante e legítimo |
| a remoção prometida não é esquecida | **já existe**: `state-closed-followup`, `followup-tracked-ref` e `backlog-ref-verifiable` (`metrics/verify.sh` confere que a issue existe) |
| o escopo da busca de consumidores é declarado, e `nenhum` não vale como "nenhum em lugar nenhum" | regra nova lendo `## Consumidores externos` de `planning.md` — hoje a seção não é lida por nenhuma das 86 regras |
| a declaração de publico/consumo corresponde ao código deste repositório | check novo, single-repo, com caso falsificante de declaração divergente |
| a versão de contrato adotada cita o checkpoint que aprovou a forma | extensão da família `human_checkpoints{}` da suíte adversarial |
| nenhuma regra nova entra sem executor, falsificante e exemplar conforme | **já existe**: checks 5 e 6 de `framework/lint/validate-source.sh` |

## Critério de matar

**Se a parte 2 não puder nascer com executor e caso falsificante, nada sobe.** Ela é a única
parte que muda o que é permitido; as partes 1 e 3 sem ela são declaração sem consequência —
e declaração sem consequência sobre contrato cruzado é precisamente o estado de hoje, com
mais arquivos.

E se o time consolidar os repositórios, ou publicar o contrato com resolução de dependência
fail-closed na CI de cada consumidor, **a proposta inteira perde a razão de existir**. Esse é
o melhor resultado possível para ela, e está escrito aqui para que ninguém a defenda por
já estar escrita.

## Aprovação

**Não há aprovação registrada.** Esta seção é preenchida pelo mecanismo de checkpoint
(`framework/skills/human-checkpoint.md`), transcrevendo a resposta de quem decide e
registrando a âncora externa — nunca pelo autor da proposta. Enquanto ela estiver assim, o
`## Status` acima diz `proposta`, e este arquivo não é citável como contrato.
