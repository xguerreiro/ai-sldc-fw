# Level policy — níveis de mudança e orçamento de diff

> **Fonte única** dos níveis (1 a 5) e do orçamento de diff por task.
> A única cópia é a do núcleo (bloco gerido do `AGENTS.md`), confrontada com esta tabela pelo
> repositório do framework. Nenhum outro arquivo redeclara estes números: `.ai/agent/delivery-router.md`,
> `.ai/skills/change-classification.md` e os templates **referenciam** esta tabela.

Nível não é burocracia: é o que decide quanto processo a mudança merece. Nível alto demais
produz cerimônia que o time abandona; nível baixo demais produz mudança grande sem
contrato, sem checkpoint e sem rollback.

**Desde a `v2.0.0` o nível decide SEÇÃO, e não mais arquivo.** Os artefatos de planejamento
vivem num arquivo só — `planning.md` —, e o que o nível governa é **quais blocos dele
existem**: Level 3 tem o bloco de spec (mais o de contrato, se a mudança tocar contrato) e
**deleta** os de design, mapa e estratégia de PRs, que são Level 4 e acima. Seção
`(OPCIONAL)` não aplicável é **deletada**, nunca preenchida com `N/A`.

Isso não afrouxa nada e não é detalhe de forma: a regra absoluta continua sendo a mesma —
**artefato que não reduz risco nem responde decisão é proibido** — e um Level 3 que preenche
as 26 seções de `planning.md` não é um Level 3 cuidadoso, é um Level 4 não classificado. O
que a consolidação removeu foi o **custo de abrir cinco arquivos**, nunca o custo de
decidir quais blocos a mudança merece.

## Orçamento de diff por task

| Level | Quando | Orçamento de diff por task |
|---|---|---|
| 1 | trivial, local, reversível, sem contrato | até 3 arquivos |
| 2 | pequeno, uma camada, teste claro | até 5 |
| 3 | atravessa duas camadas ou caso de uso novo | até 10 |
| 4 | workflow/módulo novo; API + persistência + evento/scheduler | até 10 |
| 5 | segurança, auth, pagamento, dado sensível, compliance, migração produtiva, concorrência crítica | até 10, justificativa obrigatória acima de 6 |

Esta tabela é a **fonte única**: *nenhum outro arquivo redeclara estes números — apenas
referencia esta tabela*. A cópia do núcleo é confrontada com ela e não é fonte.

### O orçamento é alerta, não regra cega

O orçamento conta **arquivos tocados por task**, não por entrega. Exceder não é proibido —
é sinal. Diante de um estouro há exatamente duas saídas legítimas:

1. **Quebrar a task** em duas, cada uma com fronteira própria; ou
2. **Registrar a justificativa** do estouro na seção `Verificação` da task, nomeando por
   que a mudança não se divide (por exemplo: renomeação mecânica que atravessa chamadores).

O que **não** é saída legítima: estourar em silêncio, ou inflar a task original "porque já
estava aberta". O estouro não justificado e não quebrado é o começo do PR que ninguém
revisa.

### Quando o estado da entrega é obrigatório

O estado (`.ai/deliveries/<delivery-id>/delivery-state.json`) é o que dá à entrega memória
entre sessões. Ele é proporcional ao nível, como todo o resto:

| Level | Estado da entrega |
|---|---|
| 1 | **opcional** |
| 2 | **opcional** |
| 3, 4, 5 | **obrigatório** |

A razão de L1/L2 serem opcionais é a mesma do princípio anti-cerimônia: mudança que cabe
numa sessão não precisa de memória entre sessões, e exigir o arquivo ali produz artefato que
não reduz risco nem responde decisão. A razão de L3+ ser obrigatório é simétrica: entrega
que atravessa camadas atravessa sessões, e sem o estado a sessão seguinte re-planeja a
partir do zero — ou, pior, re-planeja diferente.

Consequência declarada: o lint **não** acusa a ausência do arquivo, porque o nível só é
conhecido a partir de um estado ou de uma classificação, e exigi-lo reprovaria toda entrega
L2 legítima. A trava de L3+ é o **guard de transição** de `.ai/agent/state-machine.md`, não
uma regra de existência de arquivo.

## Level 1

**Quando usar.** Mudança trivial, local, reversível, sem contrato: typo em mensagem, ajuste
de texto de log, constante local, comentário, correção de formatação.

**Fluxo esperado.** Discovery leve (ler o arquivo alvo e o teste que o cobre, se houver) →
mudança → verificação declarada → resumo em uma mensagem.

**O que NÃO gerar.** Nenhum artefato durável. Nem tabela de fatias, nem classificação escrita, nem
seção de verificação, nem diretório de entrega. "Corrigir typo em mensagem de log"
deve produzir um resumo e **nenhum** artefato. Cerimônia sobre mudança trivial é o modo mais
comum de um framework de governança ser abandonado pelo time.

## Level 2

**Quando usar.** Mudança pequena, contida em **uma** camada, com teste claro: campo
opcional num DTO de resposta, validação adicional num ponto só, um caso novo num mapeamento
existente.

O campo opcional em resposta é contrato **puramente aditivo**, e por isso a rota de Level 2
segue em vez de parar — ver "O que conta como contrato puramente aditivo" em
`.ai/agent/delivery-router.md`. Remoção, renomeação, mudança de tipo ou de semântica no que
já era devolvido **não** é aditivo e para a rota, ainda que o diff seja de uma linha.

**Fluxo esperado.** Discovery leve → classificação → linha de fatia com **arquivos
permitidos** em lista fechada → implementação escopada → verificação com baseline capturado antes →
seção `Verificação` da task no `intake.md`.

**O que NÃO gerar.** `planning.md` e `safety.md` — nenhum deles, inteiros. Spec, mapa de
entrega, estratégia de PR, análise de risco e plano de rollback: nada disso reduz risco numa
mudança de uma camada com teste claro.

O template existir não é motivo para preenchê-lo, e a consolidação **não** muda isso: um
`planning.md` com uma seção dentro é o mesmo artefato proibido que cinco arquivos eram, com
uma aparência mais barata. Artefato que não reduz risco nem responde decisão é **proibido**,
e a disponibilidade dele é precisamente o que torna a proibição necessária — cerimônia sobre
mudança pequena é o modo mais comum de um framework de governança ser abandonado pelo time.

O que o Level 2 gera em disco é **um** arquivo, o `intake.md`: nível, risco, critérios
decisivos, a tabela `## Fatias`, a seção `Verificação` de cada task, premissas e a lista de
artefatos **não** gerados.

## Level 3

**Quando usar.** A mudança atravessa **duas** camadas ou introduz caso de uso novo.

**Fluxo esperado.** Este é o fluxo real, e o roteador o executa:

1. **Discovery** com evidência citada (`.ai/skills/context-discovery.md`).
2. **Classificação** com os gatilhos de escalada avaliados um a um
   (`.ai/skills/change-classification.md`). Discovery e classificação abrem o
   `planning.md`, no bloco de classificação: do Level 3 em diante não há `intake.md`.
3. **Seleção de artefatos** (`.ai/skills/artifact-selection.md`): a lista do que será
   gerado **e** a lista do que foi deliberadamente **não** gerado, com o motivo de cada
   omissão em uma linha, no relato ao humano.
4. **Clarificação** (`.ai/skills/delivery-clarification.md`): em **uma** mensagem, só o que
   muda contrato, regra de negócio, risco, rollout/rollback ou divisão — cada pergunta com
   o default que será assumido sem resposta. O resto vira premissa explícita. Grava
   `planning.clarification_done`.
5. **Spec** (`.ai/skills/spec-planning.md` + `.ai/templates/planning.md`): requisitos com
   `REQ-NNN` em EARS, critérios `Dado`/`Quando`/`Então`, rastreabilidade sem REQ órfão nem
   task fantasma, teto de **40 linhas**, mais `Nunca pode acontecer` (mecanismo e teste que
   falha sem ele) e `Comportamento externo` (como cada linha foi verificada), que ficam
   **fora** do teto. Linha `assumido` bloqueia a aprovação. Grava `artifacts.spec`. Havendo
   porta de mão única, a lente de spec (`.ai/skills/spec-review-lens.md`) roda antes do
   Gate 1.
6. **Contract check, somente se a mudança tocar contrato**
   (`.ai/skills/contract-check.md` + `.ai/templates/planning.md`): consumidores
   encontrados por **busca executada e registrada**, antes × depois, e a classificação
   `aditiva | compatível | breaking`. Grava `planning.has_contract_change` e
   `planning.contract_check_done`.
7. **Fatiamento** (`.ai/skills/task-slicing.md`): tasks pequenas, com arquivos permitidos
   em lista fechada, a coluna `REQ` apontando os `REQ` da spec, e **arquivos disjuntos
   entre tasks paralelas**. Grava `artifacts.task_slicing`.
8. **Implementação e verificação por task**, como em Level 2, com a seção `Verificação`
   no `planning.md`.

**O que NÃO gerar.** Nada que o nível não exija: Level 3 não é desculpa para preencher o
`planning.md` inteiro "por segurança". **O bloco de spec é o único bloco de planejamento
deste nível** — mais o bloco de contrato, e somente se a mudança tocar contrato. As seções
de design (`Abordagem escolhida`, `Alternativas descartadas`, `Fluxo`, `Observabilidade`),
de mapa (`Fases`, `Checkpoints`, `Estratégia de verificação`, `Critério de conclusão`) e de
estratégia de PRs são **Level 4 e acima**, e em Level 3 elas são **deletadas** do arquivo.
`safety.md` não existe neste nível.

Existir no template não é autorização para preencher: o nível é que decide, e um Level 3 que
preenche os quatro blocos não é um Level 3 cuidadoso, é um Level 4 não classificado. A
consolidação torna essa confusão **mais barata de cometer**, e é por isso que esta regra
ficou mais explícita em vez de menos.

**Onde o Level 3 para, e como ele passa.** Entrega Level 3 **com mudança de contrato** não
sai de `PLANNING` para `TASKING` sem `planning.gate1_approved = true`. A entrega entra na
**sala de espera** (`WAITING_HUMAN_CHECKPOINT`) — e, havendo checkpoint obrigatório
pendente, esse é o **único** ramo válido a partir de `PLANNING`.

A saída dela existe a partir desta versão, e é **uma**: o checkpoint do Gate 1 registrado
por `.ai/skills/human-checkpoint.md`, com a **citação literal** de quem aprovou e a
**âncora externa**. Ver `.ai/agent/human-gates.md`.

A saída que **não** existe continua não existindo: escrever `true` no campo. Isso é o
avaliado aprovando o próprio gate, e a regra `gate1-written-by-checkpoint` reprova o campo
em `true` sem o checkpoint que o escreveu.

## Level 4

**Quando usar.** Workflow ou módulo novo; mudança que combina API + persistência +
evento/scheduler.

**Fluxo esperado.** Este é o fluxo real, e o roteador o executa. É o de Level 3 **mais
cinco etapas**, e a ordem não é sugestão:

1. **Lente adversarial de spec** (`.ai/skills/spec-review-lens.md`), **antes** do Gate 1,
   quando há **porta de mão única** — contrato, schema, dependência nova ou escrita em
   terceiro. O gatilho é o risco, não o nível: a mesma lente roda num Level 3 com schema
   novo, e não roda num Level 4 sem nenhuma porta aberta. Ataca o requisito em seis vias — ambíguo, não testável, ausente, critério que passa com
   implementação errada, premissa que muda a entrega se for falsa, e **consequência de
   segunda ordem**. Grava `planning.spec_review_done`.
2. **Bloco de design** em `.ai/templates/planning.md`, com teto de **60 linhas**:
   `Abordagem escolhida`, `Alternativas descartadas` **com motivo**, `Fluxo` com caminho de
   falha, `Estado e concorrência` quando houver e `Observabilidade`. Grava
   `planning.design_doc_done`. **Limite declarado: o teto de 60 linhas não tem executor** —
   nenhuma regra o verifica, e ele não é citável como gate.
3. **Bloco de mapa** (`.ai/skills/delivery-map.md`): `Fases`, tasks por fase, dependências,
   `Checkpoints`, `Estratégia de verificação` e **`Critério de conclusão` verificável**.
   Grava `planning.delivery_map_done`.
4. **Bloco de estratégia de PRs** (`.ai/skills/pr-strategy.md`): quais PRs, o que torna cada
   um revisável sozinho, e a ordem de merge **com motivo**. Grava
   `planning.pr_strategy_done`.
5. **Bloco de rollback** em `.ai/templates/safety.md` (`.ai/skills/rollback-plan.md`),
   **obrigatório quando a entrega é operacional** — scheduler, job, fila, evento, migração
   de dados, integração externa ou mudança de contrato em produção. Grava
   `planning.is_operational` e `planning.rollback_plan_done`.

Os quatro primeiros são **blocos do mesmo arquivo**, e isso é o oposto de um desconto: o
guard de saída de `PLANNING` lê **quatro booleanos distintos** do estado, e cada campo
faltante produz **um achado próprio**. Escrever o arquivo não marca nenhum deles.

Mais o contrato explicitado e verificado antes da implementação, como no Level 3.

**O que NÃO gerar.** Implementação. Enquanto os cinco acima não estiverem feitos, não
existe mudança de Level 4 segura para codar — e o guard de saída de `PLANNING` é
**bloqueante e conjuntivo**: não há caminho parcial.

**E `planning.md` existir em disco não satisfaz nenhuma das cinco etapas.** O guard lê o
estado, campo por campo; o arquivo é onde o conteúdo mora, não a declaração de que ele
existe. Um `planning.md` com os quatro blocos vazios e os quatro booleanos em `true` é a
fabricação que esta seção existe para nomear.

**Onde o Level 4 para, e como ele passa.** O guard `PLANNING -> TASKING` em L4+ exige os
quatro booleanos de planejamento **e** todo checkpoint obrigatório aprovado com citação
literal — é o **Gate 2** ganhando mecanismo (`.ai/agent/human-gates.md`). Cada campo
faltante produz **um achado próprio**, nomeando qual: `l4-planning-artifacts` não emite
achado agregado, porque achado que não diz o que fazer não é consertado.

A saída que **não** existe é pular artefato "porque dá no mesmo". O escape legítimo é
**reclassificar com justificativa** — assumir o Level 3 e registrar a premissa —, nunca
declarar o nível 4 e entregar o processo do 3.

## Level 5

**Quando usar.** Segurança, auth, pagamento, dado sensível, compliance, migração produtiva,
concorrência crítica.

**Fluxo esperado.** O de Level 4 mais **duas** exigências, e as duas são bloqueantes:

1. **Revisão de risco** (`.ai/skills/risk-review.md` + `.ai/templates/safety.md`):
   superfície de ataque, autorização, dado sensível, falha e abuso, reversibilidade,
   achados e **veredito**. Roda **antes** da aprovação humana e **antes** de qualquer
   código. Grava `planning.risk_review_done`.
2. **Aprovação humana ancorada**: pelo menos um checkpoint em `approved` com
   `decision_quote` **e** `decision_ref` preenchidos. A citação reduz a autoatestação; a
   **âncora** é o que um terceiro confere.

Mais o **bloco de rollback** de `safety.md`, que em Level 5 é obrigatório **sempre** — não
só quando a entrega é operacional —, e a justificativa obrigatória quando o orçamento de
diff passar de 6 arquivos numa task.

**O "sempre" passou a ser verificado na `v2.0.0`.** Até a `v1.1.0` esta frase estava escrita
aqui e o executor cobrava só a perna de `planning.is_operational`: bastava declarar `false`
numa entrega Level 5 para o plano de rollback deixar de ser exigido — e quem escreve
`is_operational` é a classificação, que é o avaliado falando sobre a própria mudança.
`l4-rollback-when-operational` passou a ter **duas pernas**, e basta uma: `is_operational`
em Level 4/5, **ou** Level 5, independente do campo. Em Level 5 a condição depende do
**nível**, não de um booleano que o avaliado escolhe.

**Em Level 5 `safety.md` tem os DOIS blocos**, e eles são independentes: o de revisão de
risco e o de rollback. Apagar as seções do bloco de risco não é via de escapar do veredito —
`risk-review-verdict` cobra o veredito sempre que **qualquer** seção do bloco de risco está
presente, e a ausência do bloco inteiro é achado de `l5-risk-review`, que lê
`planning.risk_review_done` do estado. Cada uma das duas cobra o que pode ver.

**O que NÃO gerar.** Nada automático. Em Level 5 a ausência de aprovação humana registrada
não é lacuna de documentação: é impedimento (`l5-approval-anchored`).

**O veredito da revisão de risco BLOQUEIA.** `não pode seguir` não é recomendação: com a
entrega além de `PLANNING`, é achado de `risk-review-verdict`. Entrega que seguiu com ele
seguiu contra o único artefato que olhou autorização, dado sensível e reversibilidade antes
do código.

## Escalada por operação

Classificação não é só contagem de arquivos e camadas. Um Level 3 **sobe para Level 4**
quando a mudança envolve qualquer um destes gatilhos:

- scheduler novo;
- claim, lock ou idempotência;
- evento assíncrono;
- risco de duplicidade;
- entidade que pode ficar presa em estado intermediário;
- migração sensível;
- necessidade de rollback operacional.

A razão é única: todos eles produzem defeito que **não aparece no teste do caminho feliz** e
cujo conserto em produção depende de operação, não de deploy.

**Exceção.** Filtro simples sobre comportamento **já coberto e testado** pode permanecer
Level 3 — por exemplo, acrescentar uma condição de exclusão num consumidor de evento que já
existe, já é idempotente e já tem teste. A exceção só vale **registrando a premissa** no
artefato de classificação: *"permanece L3 porque o comportamento X já é coberto pelo teste
Y"*. Premissa não registrada é escalada não avaliada.

### A escalada deixou de ser prosa: ela tem regra

Qualquer um dos gatilhos acima faz a classificação gravar `planning.is_operational = true`
no estado da entrega. A partir desta versão, **entrega com `is_operational: true` e
`level: 3` é achado** (`escalation-operational`), e o único jeito de permanecer no Level 3
é a **premissa registrada em `assumptions`**, nomeando a permanência no nível.

Duas consequências, e as duas são deliberadas:

- `is_operational: true` em Level 4 ou 5 **também** passa a exigir o plano de rollback
  (`l4-rollback-when-operational`): é o campo que torna o rollback obrigatório sem depender
  do nível;
- esta é a **única** regra da família Level 4/5 que aceita uma declaração do agente como
  escape. A alternativa seria impedir a exceção legítima, e o escape é **auditável** por
  morar em `assumptions` — que é lista versionada no estado e lida por quem revisa.

**Limite declarado:** a regra afere a **presença** da premissa, nunca a validade dela.
"permanece em Level 3 porque sim" passa. Distinguir premissa boa de premissa ruim não é
decidível por regra, e fingir que é produziria um gate que aprova prosa vazia com aparência
de verificação.

## Dúvida entre dois níveis

Assuma o **maior** e registre a premissa. O custo de processo a mais numa mudança pequena é
visível e corrigível; o custo de processo a menos numa mudança grande aparece em produção.
