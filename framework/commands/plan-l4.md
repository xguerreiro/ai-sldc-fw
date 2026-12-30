# plan-l4 — planejar uma entrega Level 4 ou 5

> Documentação de superfície para o humano. A lógica está em
> `.ai/agent/delivery-router.md` e nas skills que ele carrega; este arquivo não decide nada.

## Quando usar

Quando a classificação deu **Level 4** — workflow ou módulo novo, ou mudança que combina API
+ persistência + evento/scheduler — ou **Level 5** — segurança, auth, pagamento, dado
sensível, compliance, migração produtiva, concorrência crítica.

E também quando a classificação deu Level 3 e a **escalada por operação** mordeu: scheduler
novo, claim/lock/idempotência, evento assíncrono, risco de duplicidade, entidade que pode
ficar presa em estado intermediário, migração sensível ou necessidade de rollback
operacional. Nesse caso o nível **sobe para 4**, e permanecer no 3 exige a premissa
registrada (`.ai/agent/level-policy.md`, "Escalada por operação").

Para Level 3, use `plan-delivery`. Para Level 1 ou 2, use `start-change`: os artefatos deste
comando existem instalados, e **existir não é autorização para gerar** — artefato que não
reduz risco nem responde decisão é proibido.

## Exemplo de uso em linguagem natural

```text
Preciso de um scheduler novo que dispare as campanhas agendadas, com retentativa e
idempotência por campanha. Isso mexe em API, persistência e evento.
```

```text
Vamos expor o histórico de pagamento do cliente num endpoint novo. Level 5.
```

O atalho `planejar level 4` existe e é equivalente. Linguagem natural continua válida e é o
caminho principal.

## Comportamento esperado

Na **ordem**, que é parte do contrato:

- **Lente adversarial de spec** (`.ai/skills/spec-review-lens.md`), **antes** do Gate 1,
  quando há porta de mão única (contrato, schema, dependência nova, escrita em terceiro).
  Ataca o requisito em seis vias e devolve achados com a seção atacada e o que mudaria na
  entrega. Ela **não recebe código** e **não recebe a opinião de outra revisão** — o
  isolamento é o que a torna útil. Grava `planning.spec_review_done`.
- **Spec**, **contract check** (se tocar contrato) e **clarificação**, como em Level 3.
- **Design curto** (`.ai/templates/planning.md`), com teto de **60 linhas**: problema,
  abordagem, **alternativas descartadas com motivo**, componentes, fluxo com caminho de
  falha, estado e concorrência quando houver, observabilidade e riscos. Design que não cabe
  em 60 linhas indica entrega que deveria ser fatiada. Grava `planning.design_doc_done`.
- **Mapa da entrega** (`.ai/skills/delivery-map.md`): fases pelo que cada uma torna
  **observável**, tasks paralelas com arquivos **disjuntos conferidos nos cards**,
  checkpoints antes da fase que destravam, e **critério de conclusão verificável**. Grava
  `planning.delivery_map_done`.
- **Fatiamento** (`.ai/skills/task-slicing.md`).
- **Estratégia de PRs** (`.ai/skills/pr-strategy.md`): o que torna cada PR revisável sozinho
  e a ordem de merge **com o motivo nomeado**. Grava `planning.pr_strategy_done`.
- **Plano de rollback** (`.ai/skills/rollback-plan.md`) quando a entrega é **operacional**, e
  **sempre** em Level 5: desligar antes de reverter, o que não volta atrás, e a seção de
  validação **em branco até o rollback ser exercitado**. Grava `planning.is_operational` e
  `planning.rollback_plan_done`.
- **Em Level 5, revisão de risco** (`.ai/skills/risk-review.md`), antes da aprovação humana e
  antes de qualquer código. Veredito `não pode seguir` **bloqueia**. Grava
  `planning.risk_review_done`.
- **Dependência entre entregas** (`.ai/skills/cross-delivery-dependency.md`), quando há outra
  entrega aberta no repositório.
- **Não implementa nada.** Modo Planner e modo Implementer não se misturam na mesma passada.

## Onde isto para, e como sai de lá

O guard `PLANNING -> TASKING` em **Level 4 e acima** é **bloqueante e conjuntivo**: os
três booleanos de planejamento (design, mapa, estratégia de PRs), o plano de
rollback quando a entrega é operacional, **e** todo checkpoint obrigatório em `approved` com
a **citação literal** de quem aprovou. É o **Gate 2** (`.ai/agent/human-gates.md`) com
mecanismo.

Em **Level 5** há duas exigências a mais, e as duas são bloqueantes: a revisão de risco feita
e **pelo menos um checkpoint aprovado com citação E âncora externa**. Aprovação sem âncora
não é conferível por um terceiro, e nesse nível isso não é negociável.

**Não há caminho parcial.** Cada campo faltante produz um achado próprio, nomeando qual — o
comando te diz exatamente o que falta, em vez de dizer "planejamento incompleto".

A saída que **não** existe é pular artefato "porque dá no mesmo". O escape legítimo é
**reclassificar com justificativa** — assumir o Level 3 e registrar a premissa. Entrega que
declara o nível 4 e entrega o processo do 3 é a única coisa que este guard existe para
impedir. Ver `docs/decisions/DEC-007-preco-do-nivel-critico.md` no repositório do framework.
