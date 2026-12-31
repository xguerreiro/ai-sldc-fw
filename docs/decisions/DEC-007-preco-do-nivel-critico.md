# DEC-007 — o preço do nível crítico é conjuntivo, e o escape é reclassificar

- **Status:** aceita
- **Data:** 2026-12-04
- **Versão que a implementa:** `v0.8.0`
- **Nível de mudança:** `fundacional-aditivo` (ver `EVOLUTION.md`)

> **Nota de numeração.** O roteiro desta fase pedia esta decisão como `DEC-006`. O número
> **já estava ocupado** por `DEC-006-autor-nao-e-revisor.md`, aceita na `v0.7.0` e citada no
> `CHANGELOG` e no payload. `CONVENCOES.md` §7 e `framework/agent/registry.md` dizem que
> **`DEC-` nunca é reutilizado**, então esta decisão nasce como `DEC-007`. É a **terceira**
> vez que a regra é exercida contra o próprio roteiro do framework — a `DEC-005` foi pedida
> como `DEC-004` e a `DEC-006` como `DEC-005` —, e nas três a alternativa seria apagar o
> rastro de uma decisão já tomada.

## Contexto

Até a `v0.7.0` o roteador **parava** em Level 4 e acima, e a parada era a proteção: faltavam
design doc, mapa da entrega, estratégia de PRs, revisão de risco e plano de rollback, e um
roteador que planejasse Level 4 sem eles daria **aparência** de governança sobre o que ele
não verifica.

Abrir o caminho desses dois níveis troca o modo de falha. A tentação deixa de ser a do
Level 1 — cerimônia sobre o trivial — e passa a ser a oposta: **desconto sobre o crítico**.
Toda vez que um artefato de L4/L5 é pulado "porque dá no mesmo", o nível virou Level 3 com
nome maior, e o que o Level 4 tem a mais do que o 3 é exatamente a classe de defeito que
**não aparece no teste do caminho feliz**: duplicidade sob retentativa, entidade presa em
estado intermediário, migração sem volta, autorização decidida no lugar errado.

Havia também uma trava **declarada e não cumprida** na saída de `PLANNING`. A única perna
verificada era a do **Gate 1** (`planning.has_contract_change` → `gate1_approved`), e
scheduler novo **não toca contrato nenhum**: uma entrega Level 4 de scheduler chegava a
código com o **Gate 2 aberto**, e nenhuma regra acusava.

E a ordem das etapas não era guard. A revisão adversarial da spec, quando existia, rodava
depois do Gate 1 — ou seja, o gate lia o artefato que a lente ia atacar. **Requisito ruim
que passa custa a entrega inteira; código ruim que passa custa um PR.**

## Decisão

**Abrir o caminho de Level 4 e 5 com guards BLOQUEANTES e CONJUNTIVOS, sem caminho parcial,
e com a ordem das etapas verificada.**

Em concreto, e nesta ordem de importância:

1. **O guard `PLANNING -> TASKING` em L4+ é conjuntivo**: os quatro booleanos de
   planejamento — `spec_review_done`, `design_doc_done`, `delivery_map_done`,
   `pr_strategy_done` — **mais** todo checkpoint obrigatório em `approved` com
   `decision_quote` preenchido. É o **Gate 2** ganhando mecanismo.

   > **Nota (DEC-015, item 17):** o guard que o motor executa lê **três** booleanos —
   > `design_doc_done`, `delivery_map_done` e `pr_strategy_done`. `spec_review_done` é
   > cobrado pelo risco, em qualquer nível (`spec-lens-before-gate1`). Este texto fica como
   > foi aprovado.
2. **O achado é UM POR CAMPO faltante, nomeando qual.** `l4-planning-artifacts` não emite
   achado agregado: "artefatos de planejamento incompletos" não diz o que fazer, e o que não
   diz o que fazer não é consertado.
3. **Em L5, a aprovação humana é ANCORADA**: pelo menos um checkpoint `approved` com
   `decision_quote` **e** `decision_ref` (`l5-approval-anchored`), mais
   `planning.risk_review_done` (`l5-risk-review`). A citação reduz a autoatestação; a âncora
   é o que um terceiro confere.
4. **A ordem é guard.** `spec-lens-before-gate1` acusa a entrega cujo Gate 1 está
   **aprovado** com `planning.spec_review_done` ainda pendente: um gate já aprovado com a
   lente pendente não pode ter acontecido nessa ordem.
5. **O rollback é obrigatório pela OPERAÇÃO, não pelo nível.**
   `planning.is_operational = true` — scheduler, fila, migração, integração externa — exige
   `rollback_plan_done` em L4+ (`l4-rollback-when-operational`). E `rollback_validated: true`
   exige a seção "Validação do rollback" do plano em disco, com os **quatro** campos
   preenchidos e sem placeholder (`rollback-validated-evidence`): rollback não exercitado é
   **intenção**.
6. **Breaking change declarado exige busca EXECUTADA.**
   `tasks.*.contains_breaking_change: true` exige o `contract-check.md` com a tabela de
   consumers preenchida **e** o comando de busca (`breaking-consumers-evidence`). O caso mais
   perigoso é a mudança de **semântica sem mudança de assinatura**: não quebra compilação e
   quebra comportamento.
7. **O conflito entre entregas é lido do FATO.** `cross-delivery-conflict` compara os
   arquivos permitidos dos task cards de todas as entregas **abertas** e acusa nas **duas**.
   O bloco `cross_delivery_dependencies{}` do estado não tem regra que o leia, e a inversão é
   deliberada: uma regra que lesse `conflicts_with` cobraria do avaliado a declaração do
   próprio conflito.

## Opções consideradas

| Opção | Rejeitada porque |
|---|---|
| Guard disjuntivo: "pelo menos dois dos quatro artefatos" | é desconto com aparência de critério, e o artefato pulado seria sempre o mais caro de escrever, que é o que mais reduz risco |
| Guard por nível só (L4 exige tudo, sem `is_operational`) | scheduler novo aparece em Level 3 e em Level 4, e prender o rollback ao nível deixaria de fora exatamente a entrega operacional classificada abaixo |
| Achado agregado ("planejamento incompleto") | não diz qual campo falta, e o que não diz o que fazer não é consertado |
| Cobrar a ordem por `timestamp` de cada booleano | é schema novo, e campo sem regra que o leia é campo que o agente preenche sem consequência |
| Dar gate a `artifacts.design_doc` **e** a `planning.design_doc_done` | duas travas sobre o mesmo fato, em dois campos que o avaliado escreve — a trava mais perigosa é a que existe em dois lugares e concorda em nenhum |
| Criar regra que lê `cross_delivery_dependencies.conflicts_with` | cobraria do avaliado a declaração do próprio conflito, que é a declaração que ele tem incentivo para não escrever |
| Deduzir "mais de um responsável" de um campo novo de responsáveis | campo sem regra que o leia, e o gatilho verificável já existe: o esquema de claim por issue declarado pela própria entrega |
| Manter a parada em Level 4 e esperar outra fase | a parada protegia por ausência, e ausência permanente não é governança: é o framework declarando que o nível crítico está fora do alcance dele |

## Consequências

Positivas:

- o Gate 2 deixou de ser gate **declarado** e passou a ter guard: entrega L4 de scheduler
  sem mudança de contrato não sai mais de `PLANNING` com o gate aberto;
- a **ordem** das etapas passou a ser verificável, e a mais barata de todas — a lente de
  spec — passou a vir antes do gate mais caro de desfazer;
- "rollback validado" deixou de ser um booleano e passou a ser **quatro campos em disco**;
- "breaking change" deixou de ser rótulo e passou a exigir a **busca executada**;
- conflito entre duas entregas abertas passou a aparecer nas **duas**, em vez de em nenhuma.

Negativas aceitas:

- **Uma entrega Level 4 legítima fica BLOQUEADA até produzir cinco artefatos.** É o preço, e
  ele é o ponto: o escape é **reclassificar com justificativa** — assumir o Level 3 e
  registrar a premissa —, **nunca** pular artefato. Entrega que declara o nível 4 e entrega o
  processo do 3 é a única coisa que este guard existe para impedir.
- **`escalation-operational` aceita uma declaração do agente como escape.** É a única regra
  desta família que o faz, e é deliberado: a alternativa seria impedir a exceção legítima —
  filtro simples sobre comportamento já coberto e testado. O escape é **auditável** por morar
  em `assumptions`, e a regra afere a **presença** da premissa, nunca a validade dela:
  "permanece em Level 3 porque sim" passa.
- **`planning.is_operational` é escrito pelo avaliado.** Declarar `true` e permanecer no
  Level 3 é achado; declarar `false` numa entrega de scheduler continua **indetectável**. A
  meia-trava está declarada em `framework/agent/human-gates.md` em vez de apresentada como
  cobertura.
- **`planning.design_doc_done` tem regra que o lê e NENHUMA skill que o escreva.** O roteiro
  desta fase não pediu uma skill de design doc; quem aplica o template é o modo Planner, na
  etapa de design. É o único dos onze booleanos de `planning{}` cujo escritor não é nomeável
  por caminho de arquivo, e o limite está declarado em
  `framework/templates/delivery-state.md` e em `framework/lint/rules.yaml`
  (`limite_declarado_design_doc_sem_escritor`) em vez de preenchido com um ponteiro para
  arquivo inexistente.
- **A ordem da lente é inferida por conjunção, não por timestamp.** Uma entrega que
  escrevesse `spec_review_done: true` **depois** do gate e antes do lint passa. Fechar isso
  exigiria timestamp por campo, que é schema novo.
- **`cross-delivery-conflict` e `task-issue-multidev` nascem em AVISO.** A primeira herda o
  limite de `tasks-parallel-disjoint` — compara **string** de caminho, não arquivo, então
  `src/a.py` e `./src/a.py` não se cruzam; a segunda afere **forma** de âncora (o valor
  precisa conter dígito), e `task_issue: "42"` é indistinguível de um número de issue
  legítimo num verificador que roda offline.
- **`risks[]` e `rollback_required` entram no schema SEM leitor.** Os dois existem para que a
  análise sobreviva à sessão, e nenhum satisfaz gate. A alternativa — dar gate a eles — seria
  dobrar a trava do rollback em dois campos que o avaliado escreve.

Todos os limites acima estão declarados em `framework/lint/rules.yaml`, em chaves
`limite_declarado_*`, e não em comentário de código.

## Aprovação

- **Quem:** xguerreiro
- **Quando:** 2026-12-04
- **Citação literal:** `Colar o prompt da FASE 07`

> A citação acima é a decisão de **executar a fase**, transcrita da resposta do usuário à
> pergunta de como seguir, e **não** é aprovação de conteúdo desta decisão técnica. O
> conteúdo foi escrito pelo agente que executou a fase, a partir do roteiro dela — e isso é
> exatamente a autoatestação que a `DEC-005` descreve. Declarado aqui em vez de disfarçado.
