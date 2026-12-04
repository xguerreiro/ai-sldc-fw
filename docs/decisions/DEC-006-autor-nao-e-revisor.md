# DEC-006 — autor não é revisor, e baseline é dado em vez de prosa

- **Status:** aceita
- **Data:** 2026-12-04
- **Versão que a implementa:** `v0.7.0`
- **Nível de mudança:** `fundacional-aditivo` (ver `EVOLUTION.md`)

> **Nota de numeração.** O roteiro desta fase pedia esta decisão como `DEC-005`. O número
> **já estava ocupado** por `DEC-005-aprovacao-verificavel.md`, aceita na `v0.6.0` e citada
> no `CHANGELOG` e no payload. `CONVENCOES.md` §7 e `framework/agent/registry.md` dizem que
> **`DEC-` nunca é reutilizado**, então esta decisão nasce como `DEC-006`. É a **segunda**
> vez que a regra é exercida contra o próprio roteiro do framework — a primeira foi a
> `DEC-005`, pedida como `DEC-004` —, e nas duas a alternativa seria apagar o rastro de uma
> decisão já tomada.

## Contexto

A `v0.7.0` fecha o ciclo da task até o merge: PR preparado, PR revisado contra a task,
triagem automática, e regressão classificada. Abrir esse caminho expõe **duas
autoavaliações** que eram, cada uma, o caminho mais curto para o merge.

**A primeira é autor == revisor.** Uma AI Review feita na mesma sessão que implementou herda
todas as premissas do autor, inclusive as erradas: ela não revisa, **relê**. E o artefato
produzido tem a **mesma forma** nos dois casos, o que torna a diferença invisível para quem
lê o resultado.

Pior que isso: na linhagem de origem o campo que registrava o modo tinha as consequências
**invertidas**. `self_reviewed` emitia **aviso** e `independent` **não emitia nada**. O modo
honesto custava mais que o modo falso, e o campo deixou de medir independência — passou a
medir **coragem**.

**A segunda é "já estava falhando".** Relabelar uma regressão como pré-existente passava em
todos os gates e levava direto a `PREPARING_PR`. Sem uma lista capturada **antes** da
primeira task, "pré-existente" é a opinião do avaliado sobre a própria mudança — e o
baseline existia, até a `v0.6.0`, como **prosa** no resumo e no relatório.

## Decisão

**Exigir âncora no modo `independent` e manter o modo degradado em aviso que nenhuma flag
promove; e transformar o baseline em dado estruturado comparável.**

Em concreto, e nesta ordem de importância:

1. **A assimetria é invertida e passa a ser estrutural.** `ai_review_mode: independent`
   **sem** `independence_evidence` é **erro** (`ai-review-independence-evidence`).
   `self_reviewed` é **aviso**, em toda ocorrência, inclusive em Level 1 e 2 — e **não é
   promovido nem por `--severity erro`** (`ai-review-self-reviewed-warning`). A severidade é
   pedida pela própria regra, como já acontecia com `checkpoint-decision-ref`.
2. **O gatilho da obrigatoriedade do modo é a fase da ENTREGA, nunca o status do PR.** Na
   origem a regra olhava `prs.*.status`, e o valor `"open"` — **valor canônico do próprio
   template** — isentava o PR do AI Review. Quando o gatilho de uma regra é um campo que o
   avaliado escolhe, ele escolhe o valor que isenta.
3. **O baseline passa a ser `verification_baseline{}`**, com `command`, `captured_at` e a
   lista nominal de `failing_tests`, capturado na árvore limpa **antes da primeira task**.
   `regressions_detected[].type: preexisting` só vale para teste presente naquela lista
   (`regression-against-baseline`).
4. **O protocolo da AI Review começa pela sessão, não pelo diff.** Em Level 4 e 5, sessão ou
   sub-agente **novo**, e o `implementation-report` do autor **não** entra no carregamento
   inicial: ele é a narrativa de quem escreveu o código, e lê-la primeiro troca a pergunta
   "o que este diff faz?" pela pergunta "o diff confirma o relatório?".
5. **O DoR deixa de ser autodeclarado.** `dor-checklist-coherent` cruza
   `definition_of_ready` do estado com o checklist do **card** em disco. O campo vivia no
   estado, o checklist vivia no card, e **nada lia o card**: era a última barreira antes do
   código satisfeita por declaração do avaliado sobre si mesmo.

## Opções consideradas

| Opção | Rejeitada porque |
|---|---|
| Manter o modo como observação na prosa do artefato | prosa não tem consequência, e o artefato tem a mesma forma nos dois modos: a diferença fica invisível |
| Proibir `self_reviewed` (erro) | sem mecanismo de sub-agente, toda entrega bloquearia — e a saída mais curta passaria a ser declarar `independent` com âncora fabricada, reconstruindo o defeito com os papéis trocados |
| Promover o aviso de `self_reviewed` sob `--severity erro` | mesma objeção, em modo estrito: o honesto bloqueia e o falso passa |
| Exigir que o verificador **resolva** a âncora de independência | dependência de rede dentro de um gate que roda offline, e centenas de vezes por medição de mutação |
| Cobrar a seção "Modo de revisão" no **artefato** | empurraria uma execução Level 3 a FABRICAR `self_reviewed` numa seção que deveria ter sido deletada — é o defeito medido na origem, e ele nasceu de um cabeçalho escrito fora do enum de marcação |
| Deixar o baseline em prosa e cobrar "pré-existente" por julgamento | julgamento do avaliado sobre a própria mudança não é verificável por ninguém |

## Consequências

Positivas:

- declarar independência passou a custar **mais** que declarar a verdade, que é a ordem
  certa — e a inversão é estrutural, não depende de flag;
- "pré-existente" passou a ser **comparação com lista capturada antes**, não opinião;
- o DoR passou a ser cruzado com o artefato que o descreve;
- um valor canônico do template deixou de poder isentar uma regra.

Negativas aceitas:

- **Sem mecanismo de sub-agente, toda entrega roda em modo degradado declarado.** A
  independência fica **indisponível** em vez de simulada — e o gate **não** bloqueia por
  isso. É deliberado: o degradado é um modo válido; o que o framework recusa é o degradado
  silencioso.
- **A âncora de independência é aferida por FORMA, não por conferibilidade.**
  `independence_evidence: "deadbeef"` passa, e o caso está registrado na suíte como
  legítimo-conhecido (`fixtures/rules/pr/ancora-de-independencia-opaca.json`). É o mesmo teto
  de `decision_ref` (`DEC-005`), no outro eixo.
- **O baseline é aferido pela presença, não pelo instante.** `captured_at` é escrito pelo
  avaliado, e um baseline retroagido passa na regra. O que o reduz é a lista: retroagir
  obriga a também **fabricar** `failing_tests`, que é movimento muito mais explícito. A
  âncora correspondente seria o run de CI do commit base, e exigi-la é decisão de fase
  posterior.
- **O Gate 3 reusa o mecanismo de checkpoint**, e portanto herda o teto dele: sem `gh`, a
  decisão de merge permanece auto-atestável com citação.

Todos os quatro limites estão declarados em `framework/lint/rules.yaml`, em chaves
`limite_declarado_*`, e não em comentário de código.

## Aprovação

- **Quem:** xguerreiro
- **Quando:** 2026-12-04
- **Citação literal:** `Avançar para a FASE 6`

> A citação acima é a decisão de **executar a fase**, transcrita da mensagem do usuário, e
> **não** é aprovação de conteúdo desta decisão técnica. O conteúdo foi escrito pelo agente
> que executou a fase, a partir do roteiro dela — e isso é exatamente a autoatestação que a
> `DEC-005` descreve. Declarado aqui em vez de disfarçado.
