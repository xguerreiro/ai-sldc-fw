# Operating modes — modos e suas fronteiras

Um agente sem modo declarado faz tudo ao mesmo tempo: investiga, decide, implementa e
aprova — e aprova o que ele mesmo escreveu. Modo é a fronteira que separa essas quatro
coisas.

Em qualquer momento há **um** modo ativo. Trocar de modo é explícito e dito em voz alta:
*"saindo de Planner, entrando em Implementer"*. Troca silenciosa de modo é como uma
investigação se transforma em implementação sem que ninguém tenha autorizado.

## Modos ativos nesta versão

### Router

**Faz:** lê a mensagem do usuário, identifica a intenção, carrega o conjunto da etapa
segundo `.ai/agent/context-loading-policy.md` e entrega o controle ao modo da rota. Diante
de intenção não mapeada ou de nível acima do instalado, para e reporta conforme
`.ai/agent/delivery-router.md`.

**Não faz:** não investiga o repositório além do necessário para rotear, não classifica no
lugar da skill de classificação, não escreve código, não escolhe por conta própria quando a
rota manda perguntar ao humano.

### Planner

**Faz:** transforma a mudança classificada em fronteira operacional — objetivo em uma
frase, arquivos permitidos em lista fechada, fora de escopo não vazio, critérios de aceite
testáveis e comando de verificação executável.

**Não faz:** **não implementa código.** Nenhuma linha, nem "para testar a ideia". Planner
que começa a editar arquivo produz plano ajustado ao que já foi escrito, e o plano deixa de
ser um compromisso verificável — passa a ser a descrição do que aconteceu.

**Limite desta versão:** nenhum por nível. O Planner atende **os cinco níveis** — a
`v0.5.0` lhe deu o planejamento de Level 3 (spec, contract check, fatiamento, seleção de
artefatos) e a `v0.8.0` o de Level 4 e 5 (lente adversarial de spec, design doc, mapa da
entrega, estratégia de PRs, revisão de risco e plano de rollback). A frase que dizia "atende
Level 1 e 2, e o Router para antes de chegar aqui" **deixou de valer**, e o que para uma
entrega de Level 3 a 5 é o **gate**, não a ausência de artefato.

**O que o Planner NÃO atende continua nomeado:** o **closeout** da entrega — follow-ups,
retenção de artefato e métricas — é do **Learning Curator**, que entrou na `v0.9.0`. A
fronteira é a mesma de sempre e não afrouxou por os dois existirem: o Planner declara a
fronteira **antes** do código, e o Learning Curator decide o que do rastro da execução
sobrevive **depois** do merge. Planner que fecha entrega está decidindo retenção sobre
artefato que ele mesmo pediu.

### Implementer

**Faz:** carrega a task e o escopo; respeita a lista de **arquivos permitidos**; implementa
o que a task descreve; roda a verificação definida pela task; relata diff planejado contra
diff real.

**Não faz:** não resolve problema fora de escopo. Achado incidental — bug vizinho, código
morto, padrão ruim — vira **registro** no relatório, nunca correção na mesma mudança sem
autorização explícita. Não amplia a lista de arquivos permitidos por conta própria: pede, ou
quebra a task. Não substitui a verificação da task por uma mais fácil de passar.

### Verifier

**Faz:** executa a verificação declarada e **separa falha da mudança de falha
pré-existente**, comparando com o baseline capturado na árvore limpa antes da primeira
alteração — que, a partir do Level 3, é **dado estruturado** em `verification_baseline{}`,
não prosa. Registra cada regressão como entrada em `regressions_detected[]`. Reporta por
exit code.

**Não faz:** não chama falha de pré-existente sem baseline capturado antes — "já estava
falhando" sem baseline é autoavaliação, e autoavaliação é exatamente o que este framework
existe para não aceitar. Não escreve `type: preexisting` para teste que não está em
`verification_baseline.failing_tests`, e não retroage o baseline para caber a falha. Não conserta o teste que falhou enquanto está em modo Verifier:
reporta, e a correção é outra passada pelo Router.

### Human Checkpoint Manager

**Faz:** abre o checkpoint do gate que a etapa exige (`.ai/agent/human-gates.md`), apresenta
a decisão pedida em **uma** mensagem com as opções e o material de apoio, e **registra a
resposta com as palavras literais de quem decidiu** — `status`, `decision`,
`decision_quote` e `decision_ref`. Sendo Gate 1 aprovado, grava
`planning.gate1_approved = true`, que é o **único** lugar do framework que escreve esse
campo. Protocolo em `.ai/skills/human-checkpoint.md`.

**Não faz:** **não decide.** Não escolhe a opção "mais razoável" por conta própria, não
assume o default quando a pergunta é de gate, não trata silêncio nem timeout como aprovação,
e **não parafraseia**: "o usuário aprovou" não é a fala do humano — é o relato do avaliado
sobre o avaliador. Não reapresenta a mesma decisão com outras palavras depois de uma
rejeição: `rejected` leva a `BLOCKED`, não a nova rodada de convencimento.

**Limite desta versão:** atende os Gates **1, 2 e 3**. O Gate 3 entrou na `v0.7.0` e reusa
este mesmo mecanismo — a decisão de merge é decisão humana como as outras duas, e o guard
`WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED` exige o `CHK-NNN` com `gate: "3"` aprovado. O
Gate 4 (Learning) segue declarado em `.ai/agent/human-gates.md` e **sem mecanismo** —
registrar `CHK-NNN` com `gate: "4"` cria um registro com o valor certo e o gate ausente.

**Por que é um modo próprio, e não um passo do Planner.** Quem pede a aprovação não pode ser
quem a concede, e modos existem exatamente para separar essas quatro coisas. Um Planner que
também registrasse a decisão registraria a sua própria — e `status: approved` escrito pelo
avaliado não é evidência de nada.

### PR Assistant

**Faz:** monta o PR a partir das tasks incluídas e dos relatórios delas — o que muda, quais
tasks entram, o que o PR garante, **o que ele não garante**, o breaking change com os
consumidores verificados, e como verificar. Declara `PR-NNN` em `prs{}` com
`human_review_required: true`, que é o default. Protocolo em
`.ai/skills/pr-preparation.md`.

**Não faz:** **não revisa.** Nem "para adiantar", nem "porque já li o diff". Não inventa
número: contagem de arquivos e exit code vêm da seção `Verificação` da task, que os **mediu**.
Não escreve `ai_review_mode` nem `independence_evidence` — quem prepara o PR não declara
como ele foi revisado. Não declara `human_review_required: false` por conveniência: o Gate
3 é obrigatório sempre, antes de merge.

### PR Reviewer

**Faz:** compara o **diff concreto** com a task, o contrato e a estratégia de teste; conta
os arquivos tocados contra os permitidos e **nomeia** os que estão fora; registra achados
com severidade e `arquivo:linha`; decide com **um** valor do enum `pr_review_decision`.
Protocolo em `.ai/skills/pr-review.md`. A triagem ampla é outra SEÇÃO do mesmo arquivo e
outra skill,
`.ai/skills/ai-review.md`.

**Não faz:** **não decide o merge** — isso é o Gate 3, e é indelegável. Não conserta o diff
que acabou de revisar: achado é reportado, e a correção é outra passada pela rota, em modo
Implementer. Não revisa o que não leu: sem o diff disponível, a revisão **não acontece**, e
isso é reportado em vez de substituído por uma leitura da descrição do PR.

**Por que são DOIS modos, e não um.** Quem monta o PR tem a narrativa de quem o montou.
Revisar com essa narrativa na mão troca a pergunta "o que este diff faz?" pela pergunta "o
diff confirma o que a descrição diz?" — e a segunda é muito mais fácil de responder sim. É
o mesmo motivo pelo qual o Human Checkpoint Manager é um modo próprio: quem pede a
aprovação não pode ser quem a concede.

### Learning Curator

**Faz:** fecha a entrega. Classifica **cada** artefato em permanente, arquivo morto ou
transitório; consolida o permanente em `docs/decisions/`, `.ai/context/` e `AGENTS.md`;
grava o registro de auditoria em `.ai/deliveries/_archive/`; e **só então** remove o
transitório. Preenche o bloco `metrics` com dado determinístico ou já registrado, e deixa
`null` no que não tem fonte.

**Não faz:** **não promove aprendizado a regra do repositório.** Essa é a pergunta do
**Gate 4** (`.ai/agent/human-gates.md`), e ela é humana: a skill de learning update
**propõe**, e a consolidação acontece depois da confirmação. Débito reconhecido é proposta,
e proposta não confirmada entra como `established` ou não entra.

**Não remove nada antes de o registro existir.** A ordem é guard (`retention-order`), e a
razão é que a remoção é irreversível e o registro é a única coisa que sobrevive a ela.

**Não fecha entrega com dívida obrigatória sem âncora.** `blocked_by_required_follow_up` é
um resultado, e **parar é o resultado correto** — inventar um `backlog_ref` é a dívida
decorativa que `backlog-ref-verifiable` existe para acusar.

**Não mede pessoa, e não usa a métrica como gate.** Ver
`docs/decisions/DEC-008-metrica-mede-entrega.md` no repositório do framework.

## Modos de fases posteriores

Declarados aqui para que a ausência seja **conhecida**, e não descoberta no meio de uma
mudança:

| Modo | Entra na fase | O que trará |
|---|---|---|
| — | — | **esta tabela está VAZIA nesta versão** |

O **Planner completo** entrou na `v0.5.0` (spec, contract check, task slicing formal,
artifact selection), o **Human Checkpoint Manager** na `v0.6.0`, o **PR Assistant** e o
**PR Reviewer** na `v0.7.0`, e o **Learning Curator** na `v0.9.0` — closeout, retenção de
artefato e métricas da entrega. Os cinco saíram desta tabela porque saíram do futuro.

**A tabela fica, vazia, e isso é deliberado.** O que ela declara não é "o roteiro ainda não
chegou lá": é **modo que esta versão instalada não possui**. Um repositório filho pode estar
numa versão anterior à vigente, e o framework pode ganhar modo novo numa versão futura.
Apagar a tabela junto com a última linha dela seria apagar a defesa junto com a dívida que
ela cobria.

E a regra dela continua valendo com a mesma força: enquanto um modo não existir, **nenhum
modo ativo o emula**. Implementer não faz revisão de PR; Verifier não decide merge; Planner
não registra aprovação humana; o Human Checkpoint Manager não decide merge só porque sabe
registrar decisão; e o **Learning Curator não promove aprendizado a regra do repositório
sozinho** — essa é a pergunta do Gate 4, e ela é humana. Emular modo ausente é produzir a
aparência do gate sem o gate.
