---
skill: "change-classification"
use_when: "Depois do discovery e antes de qualquer planejamento ou implementação. Toda mudança passa por aqui, inclusive a que parece obviamente trivial."
loads: [".ai/agent/level-policy.md — por seção, na carga completa do núcleo", ".ai/templates/intake.md — só Level 2", ".ai/templates/planning.md — o bloco de classificação, só Level 3+: as seções do primeiro ao segundo ponteiro a seguir; Consumidores externos só com borda pública", ".ai/templates/planning.md#Nível e risco", ".ai/templates/planning.md#Resíduos encontrados", ".ai/agent/delivery-router.md — por seção, na carga completa do núcleo"]
avoid_loading: ["docs/", ".ai/examples/", ".ai/deliveries/_archive/", "templates de implementação", "skills de implementação"]
---

# Skill: change classification

## Objetivo

Atribuir à mudança um **nível de 1 a 5** e um nível de risco, com justificativa por critério
decisivo, e dizer explicitamente **o que faria o nível subir**.

**Fonte única dos níveis e do orçamento de diff: `.ai/agent/level-policy.md`.** Esta skill
não redeclara números — ela lê de lá.

## Entrada mínima

- A saída do discovery: arquivos afetados citados, padrões aplicáveis, comandos de
  verificação executados, riscos e desconhecidos.
- O pedido do usuário, com o objetivo da mudança.

Sem discovery não há classificação: classificar sem saber quais arquivos a mudança toca é
chutar o nível e depois justificá-lo.

## Protocolo

1. **Avalie os critérios**, um a um, e anote a resposta de cada:
   - **escopo** — quantos arquivos, quantos módulos;
   - **camadas atravessadas** — uma, duas, mais;
   - **contrato** — alguma borda pública muda (assinatura, endpoint, payload, evento,
     retorno)? Há consumidor fora do módulo?
   - **schema** — há mudança de dado persistido ou de formato trocado entre sistemas?
   - **segurança** — a mudança muda **quem pode fazer o quê**, ou **como se prova quem é
     quem**? Expõe, guarda ou transmite dado sensível **novo**, ou o mostra a quem não o via?
     Tocar auth ou dado pessoal sem mudar nada disso não é Level 5;
   - **migração** — há migração? Ela tem volta (expand/contract, sem destruir dado nem
     travar tabela grande)?
   - **assincronia** — evento, fila, scheduler, concorrência;
   - **risco** — o que acontece se isto estiver errado em produção, e quão reversível é;
   - **incerteza** — quantos desconhecidos relevantes restaram do discovery.
2. **Atribua o nível** usando a tabela e as seções de nível de `.ai/agent/level-policy.md`.
   As perguntas do passo 1 decidem o nível pelo **impacto**, e não pela presença do domínio:
   "toca auth", "tem migração" e "tem evento" não são critérios decisivos.
3. **Avalie a escalada por operação**, gatilho por gatilho, pela lista de
   `.ai/agent/level-policy.md`, seção "Escalada por operação". Registre cada um como
   *presente* ou *ausente* — gatilho não avaliado é escalada não avaliada.

   **Havendo qualquer gatilho presente, grave `planning.is_operational = true`** no estado
   da entrega, e **suba o nível para 4**. O campo é lido por duas regras:
   `l4-rollback-when-operational`, que passa a exigir o plano de rollback, e
   `escalation-operational`, que acusa a entrega que declara `true` e **permanece** abaixo
   de Level 4.

   Para a exceção — gatilho já coberto e testado no comportamento existente — registre a
   premissa em `assumptions`, **nomeando o nível em que a entrega ficou**: é ela que a regra
   procura, e premissa não registrada é escalada não avaliada.

   **Grave as portas de mão única**, uma a uma, com o booleano: `planning.has_schema_change`
   (schema ou migração), `planning.has_new_dependency` (biblioteca, serviço ou ferramenta
   nova) e `planning.writes_third_party` (escrita em sistema que este repositório não
   controla). `has_contract_change` é da `.ai/skills/contract-check.md`. Qualquer uma em
   `true`, ou ausente, dispara a lente de spec antes do Gate 1, em qualquer nível
   (`spec-lens-before-gate1`).
4. **Em dúvida entre dois níveis, assuma o maior** e **registre a premissa** que levaria ao
   menor. Dúvida é fato desconhecido: quando o pedido ou o discovery responde a pergunta que
   separa os dois níveis, vale o nível da resposta (`.ai/agent/level-policy.md`, "Dúvida
   entre dois níveis"). A dúvida resolvida para baixo em silêncio é o jeito mais barato de transformar
   Level 4 em Level 2.
5. **Confira o orçamento de diff** do nível atribuído contra a lista de arquivos do
   discovery. Estouro previsto já na classificação é sinal de quebra de task, não de nível
   errado.
6. **Abra a entrega com o gerador, do Level 2 em diante.** Nunca copie o template à mão:

   ```bash
   python3 .ai/bin/new-delivery.py --root . --level <N> --risk <low|medium|high|critical> \
     [--contract] [--schema] [--operational] [--sensitive] [--new-dependency] [--third-party] \
     [--title "<título>"]
   ```

   Cada flag é a resposta que os passos 1 e 3 já deram: `--contract`, contrato que não é
   puramente aditivo; `--schema`, schema ou migração; `--operational`, gatilho de escalada
   presente (só com `--level 4` ou `5`); `--sensitive`, segurança ou dado sensível;
   `--new-dependency` e `--third-party`, as outras portas de mão única. O gerador cria
   `.ai/deliveries/<id>/` com o `delivery-state.json` (o `level` inteiro, `status` e
   `transitions` coerentes, `planning{}` e `artifacts{}` pelas flags) e o artefato do nível:
   `intake.md` no Level 2, `planning.md` do Level 3 em diante, só com as seções que o nível
   e as flags exigem. No modo global o script é `bin/new-delivery.py` sob o caminho do
   payload que o bloco gerenciado do `AGENTS.md` declara.

   Depois **preencha** cada `<…>` do esqueleto, começando pelo bloco de classificação.
   Troque o placeholder; não apague seção nem linha fixa. O esqueleto recém-gerado
   **reprova** no lint, de propósito: o que o lint acusa é o que falta preencher. Level 1
   não abre entrega, e o gerador recusa.
7. **Devolva o resultado ao roteador.** Level 1 ou 2 sem contrato segue direto; Level 3, 4
   e 5 seguem para o caminho de planejamento do seu nível, conforme
   `.ai/agent/delivery-router.md`. **Não existe parada por nível** — o que para uma entrega de Level 3 a 5 é o **gate**, não a ausência de artefato.

## Saída esperada

Quatro coisas, sempre:

1. **nível** (1 a 5) e **risco** (baixo, médio, alto);
2. **justificativa em uma frase por critério decisivo** — só os critérios que de fato
   decidiram; critério irrelevante não ganha parágrafo;
3. **o que faria o nível subir** — a lista concreta de condições que, se verdadeiras,
   elevariam a classificação;
4. **premissas** registradas, inclusive a da exceção de escalada, quando usada.

Em Level 1, a saída vive na conversa. Em Level 2, no formato de
`.ai/templates/intake.md`. Do Level 3 em diante, no bloco de classificação que abre o
`.ai/templates/planning.md`.

## Limites

- Não redeclara níveis nem orçamento de diff: **referencia** `.ai/agent/level-policy.md`.
- Não planeja, não fatia e não implementa.
- Não arredonda o nível para baixo para caber no que o framework instalado sabe fazer. A
  classificação descreve a mudança; a parada por falta de artefato é consequência dela, e
  não motivo para mudá-la.
- Não decide sozinha dúvida que muda contrato, regra de negócio, risco, rollout/rollback ou
  divisão: isso é pergunta ao humano.
