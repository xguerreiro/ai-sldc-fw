# Level policy — níveis de mudança e orçamento de diff

> **Fonte única** dos níveis (1 a 5) e do orçamento de diff por task.
> Nenhum outro arquivo do framework redeclara estes números: `.ai/agent/delivery-router.md`,
> `.ai/skills/change-classification.md` e os templates **referenciam** esta tabela.

Nível não é burocracia: é o que decide quanto processo a mudança merece. Nível alto demais
produz cerimônia que o time abandona; nível baixo demais produz mudança grande sem
contrato, sem checkpoint e sem rollback.

## Orçamento de diff por task

| Level | Quando | Orçamento de diff por task |
|---|---|---|
| 1 | trivial, local, reversível, sem contrato | até 3 arquivos |
| 2 | pequeno, uma camada, teste claro | até 5 |
| 3 | atravessa duas camadas ou caso de uso novo | até 10 |
| 4 | workflow/módulo novo; API + persistência + evento/scheduler | até 10 |
| 5 | segurança, auth, pagamento, dado sensível, compliance, migração produtiva, concorrência crítica | até 10, justificativa obrigatória acima de 6 |

Esta tabela é a **fonte única**: *nenhum outro arquivo redeclara estes números — apenas
referencia esta tabela*.

### O orçamento é alerta, não regra cega

O orçamento conta **arquivos tocados por task**, não por entrega. Exceder não é proibido —
é sinal. Diante de um estouro há exatamente duas saídas legítimas:

1. **Quebrar a task** em duas, cada uma com fronteira própria; ou
2. **Registrar a justificativa** do estouro no relatório de implementação, nomeando por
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

**O que NÃO gerar.** Nenhum artefato durável. Nem task card, nem classificação escrita, nem
relatório de implementação, nem diretório de entrega. "Corrigir typo em mensagem de log"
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

**Fluxo esperado.** Discovery leve → classificação → task card com **arquivos permitidos**
em lista fechada → implementação escopada → verificação com baseline capturado antes →
relatório curto de implementação.

**O que NÃO gerar.** Spec, mapa de entrega, estratégia de PR, análise de risco, plano de
rollback. Nada disso reduz risco numa mudança de uma camada com teste claro, e nenhum deles
existe como template nesta versão do framework.

## Level 3

**Quando usar.** A mudança atravessa **duas** camadas ou introduz caso de uso novo.

**Fluxo esperado.** Este é o fluxo real, e o roteador o executa:

1. **Discovery** com evidência citada (`.ai/skills/context-discovery.md`).
2. **Classificação** com os gatilhos de escalada avaliados um a um
   (`.ai/skills/change-classification.md`).
3. **Seleção de artefatos** (`.ai/skills/artifact-selection.md`): a lista do que será
   gerado **e** a lista do que foi deliberadamente **não** gerado, com o motivo de cada
   omissão em uma linha.
4. **Clarificação** (`.ai/skills/delivery-clarification.md`): em **uma** mensagem, só o que
   muda contrato, regra de negócio, risco, rollout/rollback ou divisão — cada pergunta com
   o default que será assumido sem resposta. O resto vira premissa explícita. Grava
   `planning.clarification_done`.
5. **Spec** (`.ai/skills/spec-planning.md` + `.ai/templates/spec.md`): requisitos com
   `REQ-NNN` em EARS, critérios `Dado`/`Quando`/`Então`, rastreabilidade sem REQ órfão nem
   task fantasma, teto de **40 linhas**. Grava `artifacts.spec`.
6. **Contract check, somente se a mudança tocar contrato**
   (`.ai/skills/contract-check.md` + `.ai/templates/contract-check.md`): consumidores
   encontrados por **busca executada e registrada**, antes × depois, e a classificação
   `aditiva | compatível | breaking`. Grava `planning.has_contract_change` e
   `planning.contract_check_done`.
7. **Fatiamento** (`.ai/skills/task-slicing.md`): tasks pequenas, com arquivos permitidos
   em lista fechada, `requirements` apontando os `REQ` da spec, e **arquivos disjuntos
   entre tasks paralelas**. Grava `artifacts.task_slicing`.
8. **Implementação, verificação e relatório por task**, como em Level 2.

**O que NÃO gerar.** Nada que o nível não exija: Level 3 não é desculpa para produzir todo
o conjunto de artefatos "por segurança". **A spec é o único artefato de planejamento deste
nível.** Design doc, delivery map, estratégia de PR, análise de risco e plano de rollback
são Level 4 e acima, e não existem nesta versão instalada.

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

**Fluxo esperado.** O de Level 3 mais: contrato explicitado e verificado antes da
implementação, estratégia de PR, risco e rollback declarados.

**O que NÃO gerar.** Implementação. Enquanto o contrato não estiver explicitado e
verificado, não existe mudança de Level 4 segura para codar.

> **Nesta versão do framework o roteador para em Level 4 e reporta.** O contrato já tem
> artefato (`.ai/templates/contract-check.md`), mas estratégia de PR, análise de risco e
> plano de rollback não existem — e sem eles o nível não está coberto.

## Level 5

**Quando usar.** Segurança, auth, pagamento, dado sensível, compliance, migração produtiva,
concorrência crítica.

**Fluxo esperado.** O de Level 4 mais: checkpoint humano **antes** da implementação,
aprovação explícita de quem responde pelo risco, e justificativa obrigatória quando o
orçamento de diff passar de 6 arquivos numa task.

**O que NÃO gerar.** Nada automático. Em Level 5 a ausência de aprovação humana registrada
não é lacuna de documentação: é impedimento.

> **Nesta versão do framework o roteador para em Level 5 e reporta.** O registro de
> aprovação humana com âncora externa **passou a existir** (`.ai/agent/human-gates.md`,
> Gate 1 e Gate 2), e em Level 5 a âncora é **obrigatória sempre** — mas estratégia de PR,
> análise de risco e plano de rollback continuam sem artefato, e sem eles o nível não está
> coberto. Checkpoint existente não cobre nível: cobre gate.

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

## Dúvida entre dois níveis

Assuma o **maior** e registre a premissa. O custo de processo a mais numa mudança pequena é
visível e corrigível; o custo de processo a menos numa mudança grande aparece em produção.
