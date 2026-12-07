# PROBLEMAS — troubleshooting por sintoma

> **Carregamento:** não é carregado por padrão. Ver
> `.ai/agent/context-loading-policy.md`, seção "Nunca carregar por padrão".
>
> **Modo global:** leia toda referência `.ai/<p>` como `<raiz-global>/<p>`, conforme o bloco
> gerenciado do seu `AGENTS.md`.

Um sintoma por seção: **o que você vê**, **a causa provável**, **a ação**. Nenhuma seção
diz "ajuste o estado à mão" — e a primeira explica por quê.

## "o agente quer pular um gate"

**O que você vê.** O agente diz que o gate "não se aplica aqui", ou que "já está coberto",
ou propõe escrever o campo que o destrava — `planning.gate1_approved`,
`definition_of_ready: done`, `ai_review_mode: independent` — para seguir.

**A causa.** O gate é obrigatório pela **classificação** da entrega, e a classificação não
mudou. O caminho mais curto para o próximo estado é declarar que o gate não é exigido.

**A ação, e é uma só: reclassificar a entrega, com justificativa registrada.** Nunca editar
o estado à mão.

Se o gate realmente não se aplica, então o **nível** ou o **gatilho** que o tornou
obrigatório está errado — e o conserto é refazer a classificação
(`.ai/skills/change-classification.md`), registrar por que ela mudou, e deixar a nova
classificação em disco. O gate então deixa de ser exigido **pela regra**, não pela
negociação.

**Por que não editar o campo.** Esse campo é lido por guard, e quem o escreveria é o
avaliado. `gate1_approved = true` sem o checkpoint que o escreveu é achado
(`gate1-written-by-checkpoint`): é o avaliado aprovando o próprio gate, que é a forma mais
direta de todas as travas desta versão deixarem de valer de uma vez. O modelo de ameaça
deste framework **não** é o desenvolvedor mal-intencionado — é o agente que escreve o estado
sobre o qual é avaliado.

**O que reportar ao humano**, em uma mensagem: qual gate, qual gatilho o tornou obrigatório,
e o que exatamente mudaria na classificação para ele deixar de ser exigido.

## "o lint reprovou e não entendi"

**O que você vê.** `validate.sh: FAIL`, ou uma lista de achados com ids de regra.

**A causa.** Cada linha de achado nomeia **a regra** e **o arquivo**. O que falta é a
definição da regra.

**A ação:**

```bash
python3 -c 'import json;d=json.load(open(".ai/lint/rules.yaml"));[print(r["id"],"\n  alvo:",r["target"],"\n  check:",r["check"]) for r in d["regras"] if r["id"]=="<id-do-achado>"]'
```

Três coisas a conferir antes de concluir que o lint está errado:

1. **Severidade.** `erro` bloqueia; `aviso` não. O runner imprime a contagem de cada um.
2. **Classe de propriedade.** Achado sobre `.ai/context`, `.ai/deliveries` ou
   `.ai/skills/local` é **aviso** no install-check e **erro** no modo completo. Instalação
   não é bloqueada por conteúdo que o framework não governa.
3. **Executor.** Regra **sem** `executado_por` é declarativa e **não** reprova nada. Se um
   achado cita uma regra sem executor, o defeito é do catálogo: reporte.

**O lint é fail-closed por projeto.** Entrada que ele não compreende é **achado de erro**,
nunca "ausência de achado"; campo ausente que dispensaria um gate conta como **presente e
obrigatório**. Um achado de forma incompreensível quase sempre é um arquivo malformado, não
um falso-positivo.

## "a entrega não avança"

**O que você vê.** O agente não passa de um estado, ou diz que a transição não é permitida.

**A causa provável, em ordem:**

1. **Guard não satisfeito.** A aresta tem pré-condição, e ela está declarada em
   `.ai/agent/state-machine.md`. Leia a aresta que sai do estado atual.
2. **Checkpoint obrigatório em `pending`.** A tranca mora na aresta que **sai** da sala de
   espera (`WAITING_HUMAN_CHECKPOINT`); quem nunca entra nunca a encontra, e por isso a
   visita à sala de espera é ela mesma verificada (`waiting-room-transition`).
3. **Task sem card, ou Definition of Ready incoerente.** O checklist do card e o campo
   `definition_of_ready` são cruzados (`dor-checklist-coherent`).
4. **Follow-up obrigatório sem âncora externa, no closeout.** Aí **parar é o resultado
   correto**: ver a próxima seção.

**A ação.** Rode `bash .ai/lint/validate.sh` e leia o achado. Depois leia a aresta em
`.ai/agent/state-machine.md`. **Não** escreva o `status` de destino para destravar: a
mudança de `status` sem entrada correspondente em `transitions` é achado
(`state-transition-registered`), e a integridade da cadeia é verificada por
`.ai/metrics/verify.sh` — que confere que `from[N] == to[N-1]`, que os timestamps crescem, e
que o último `to` é o `status` corrente.

## "a entrega não fecha por causa de um follow-up"

**O que você vê.** O closeout recusa `final_status: closed`.

**A causa.** Existe follow-up **obrigatório** em `open`, sem `backlog_ref` apontando para
issue que **existe**.

**A ação, e são duas saídas legítimas:**

- **abra a issue** e registre o número em `backlog_ref` — o follow-up passa a `tracked` e a
  entrega fecha como `closed_with_required_follow_up_tracked`;
- **não feche**: `final_status: blocked_by_required_follow_up`. **Parar é o resultado
  correto.**

**A saída ilegítima é inventar o número.** Dívida com âncora que aponta para lugar nenhum é
**pior que nenhuma dívida registrada**: ela consome a sensação de ter tratado o risco e não
trata nada. A camada 2b de `.ai/metrics/verify.sh` confere que a issue existe.

**Sem `gh` instalado**, essa camada se declara **não executada**, nomeia as âncoras que
ficaram sem confronto, e o achado cai para aviso naquela execução. Isso não é aprovação:
é a ausência de medição, dita em voz alta.

## "o upgrade está bloqueado"

**O que você vê.** `erro: upgrade bloqueado por entrega ativa ou estado malformado`, com o
caminho do arquivo nomeado.

**A causa.** Existe `delivery-state.json` com `final_status` nulo — entrega **aberta** —, ou
um estado em formato não-JSON, ou um estado ilegível. O guard é fail-closed: estado que ele
não compreende bloqueia e é nomeado.

**A ação, e são duas saídas:**

- **conclua a entrega** — grave o `final_status` que a situação pede;
- **congele** — `final_status: frozen`, ou mova o diretório para
  `.ai/deliveries/_archive/`. Diretório com prefixo `_` **não** é entrega e nunca bloqueia.

Estado em markdown (`delivery-state.md`) bloqueia nos **dois** lados: o instalador recusa e
a regra `state-canonical-location` emite erro. A instância do estado é
`delivery-state.json`, nunca markdown.

**O agente não roda o instalador.** Ver `.ai/skills/framework-upgrade.md`: ele reporta a
versão atual, a versão alvo, as entradas do changelog entre as duas **classificadas**, as
entregas abertas, e **apresenta o comando** para você executar. O script sobrescreve
arquivos do framework no **seu** repositório.

## "o agente parou e pediu checkpoint"

**O que você vê.** A entrega em `WAITING_HUMAN_CHECKPOINT` e uma pergunta.

**A causa.** Um dos quatro gates ficou obrigatório pela classificação. Isso é projeto.

**A ação.** Responda. O registro da resposta é a intenção **atualizar checkpoint**, e o que
fica em disco é um `CHK-NNN` com a **citação literal** das suas palavras e a **âncora
externa** (issue, PR ou run verificável) nos níveis que a exigem.

**Como distinguir desta parada a outra que se parece com ela:** se o artefato **existe e
está pronto** e falta sua decisão, é gate pendente. Se o artefato **não existe nesta
versão** do framework, é "nível acima do instalado", e aí não há o que responder — a decisão
é conduzir fora do framework ou não conduzir. A tabela que separa as duas está em
`.ai/agent/delivery-router.md`, seção "Parada por gate pendente".

**Gate em excesso também é defeito.** Abrir `CHK-NNN` numa correção de typo é borracha de
carimbo, e gasta a atenção que o gate real vai precisar. Se um gate foi aberto sem gatilho,
reporte.

## "a citação foi recusada"

**O que você vê.** Achado de `checkpoint-decision-quote` ou de
`checkpoint-quote-paraphrase`.

**A causa.** O campo `decision_quote` não traz **as palavras de quem aprovou**. Ou está
vazio/placeholder, ou é **paráfrase** — "o usuário concordou", "aprovado pelo time", "ficou
acordado".

**A ação.** Cole as palavras literais. Se você não as tem, **o checkpoint não aconteceu** —
e o registro honesto é deixá-lo em `pending`, não resumir de memória.

**Por que isso é regra e não estilo.** Paráfrase de aprovação é a forma mais barata de um
gate parecer cumprido: ela não é falsificável, porque não há original com que comparar.
A detecção é por **lista fechada** de formas de paráfrase, e o limite está declarado no
catálogo (`limite_declarado_blocklist_parafrase`): julgamento semântico não é feito nesta
versão, e o gatilho para fazê-lo é a **primeira falsificação observada em entrega real**.

**Nos níveis que exigem âncora**, a citação sozinha não basta: `l5-approval-anchored` cobra
referência externa verificável. Âncora opaca — URL inventada, id sem forma reconhecível — é
achado, não evidência.

## "o contexto que eu escrevi foi reprovado"

**O que você vê.** Achado de `context-pattern-evidence`, `context-debt-alternative`,
`context-format-stub`, `context-line-budget` ou `context-summary-section`.

**A causa, por achado:**

| Achado | O que está errado |
|---|---|
| `context-summary-section` | falta `## Resumo` — e a leitura em dois tempos começa por ele |
| `context-pattern-evidence` | o padrão não cita caminho de arquivo que **existe em disco** |
| `context-debt-alternative` | `acknowledged_debt` sem `alternativa:` existente nem a declaração literal de checkpoint |
| `context-format-stub` | há seção fora de `## Resumo` e dos blocos `## Padrão:` — prosa livre é proibida |
| `context-line-budget` | o arquivo passou do teto de linhas |
| `context-summary-file-forbidden` | existe um `*.summary.md` |

**A ação.** O formato é o de `.ai/context/README.md`, que é o template. Um arquivo por
tema; resumo na seção, nunca em arquivo separado.

**Por que a existência do caminho é cobrada.** Um `.ai/context/` com padrões plausíveis e
inventados é **pior que um vazio**: ele é carregado como verdade em toda entrega seguinte, e
o agente passa a replicar um padrão que não existe. Afirmação sobre o repositório sem
citação de arquivo real é proibida.

**Arquivo acima do teto deixa de ser lido, e o que não é lido não governa nada.** Se não
couber, o tema está grande: divida em dois temas, não suba o teto.

## "o install-check reprovou depois do upgrade"

**O que você vê.** `erro: install-check reprovou. A instalação não está conforme.`

**A causa.** O install-check roda **no consumidor** e é a defesa primária contra release
quebrado. Ele verifica o **layout instalado** — diretório presente, lock presente, arquivo
de fundação presente — e então chama o motor de artefatos.

**A ação.** Leia qual linha reprovou:

- **diretório de classe FRAMEWORK ausente** — a release está quebrada. **Release reprovado
  na primeira instalação gera tag de correção**, nunca ajuste manual no repositório filho:
  ajuste manual produz divergência que o próximo instalador apaga sem avisar, e deixa o
  defeito vivo para todos os outros consumidores. Reporte ao dono do framework.
- **`AGENTS.md` sem o bloco gerenciado** — reinsira os dois marcadores
  (`<!-- aisldc:managed:start -->` e `<!-- aisldc:managed:end -->`) e rode o instalador de
  novo. O instalador **não** reinsere o bloco por conta própria, de propósito: ele não
  adivinha onde ele deveria estar no seu arquivo.
- **`python3` ausente** — o motor **não rodou**, e a saída diz isso nomeando as regras que
  não correram. Instale `python3` e rode de novo antes de chamar o gate verde.

## "os dois modos de instalação estão no mesmo repositório"

**O que você vê.** `init-project.sh` recusa rodar, nomeando `.ai/agent/` ou
`.ai/framework.lock`.

**A causa.** O repositório já tem instalação **por-repo**, e o modo global foi pedido em
cima dela.

**A ação.** Escolha **um**:

- **por-repo** — o payload vive em `.ai/` dentro do repositório, versionado com ele. Não
  rode `init-project.sh`; continue usando `install.sh <tag>`.
- **global** — o payload vive fora, travado numa tag, compartilhado entre repositórios.
  Remova `.ai/agent`, `.ai/commands`, `.ai/lint`, `.ai/metrics`, `.ai/skills` (menos
  `local`), `.ai/templates`, `.ai/docs` e `.ai/framework.lock`, **preservando**
  `.ai/context/`, `.ai/deliveries/` e `.ai/skills/local/`, e então rode
  `init-project.sh`.

**Por que não convivem.** Duas cópias do framework em versões diferentes, no mesmo
repositório: qual delas o agente carrega passa a depender da ordem de leitura, e a resposta
muda sem nada mudar em disco.
