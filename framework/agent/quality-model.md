# Quality model — o que faz uma mudança assistida por IA ser aceitável

Mudança assistida por IA não é aceita por parecer bem escrita. É aceita por satisfazer
critérios verificáveis e por ter passado pelas revisões que o nível exige.

## Critérios de aceitação

Uma mudança é aceitável quando **todos** valem:

1. **Escopo respeitado.** Os arquivos tocados são os arquivos permitidos. Arquivo fora da
   lista aparece no relatório com justificativa, nunca em silêncio.
2. **Critério de aceite testável e verificado.** Cada critério tem evidência: nome de teste,
   saída de comando, ou caminho e linha. Critério "verificado por inspeção" é critério não
   verificado.
3. **Verificação executada, não presumida.** O comando declarado rodou neste repositório, e
   o resultado é o exit code. Nenhum gate deste framework é avaliado por inspeção visual de
   saída.
4. **Baseline capturado antes, e capturado como DADO.** A lista de testes que já falhavam
   na árvore limpa foi capturada **antes** da primeira alteração — e, a partir do Level 3,
   ela mora em `verification_baseline{}`, no estado da entrega, com o comando, o instante da
   captura e os nomes. Sem ela, nenhuma falha pode ser classificada como pré-existente, e
   regressão chamada de pré-existente sem o teste naquela lista é achado
   (`regression-against-baseline`).

   Até a versão anterior o baseline era **prosa**. "Já estava falhando" em prosa é opinião
   do avaliado sobre a própria mudança, e relabelar regressão como pré-existente passava em
   todos os gates e levava direto a `PREPARING_PR`.
5. **Achados incidentais registrados, não corrigidos.** O que foi notado fora do escopo está
   escrito; `nenhum` é resposta válida. Correção oportunista some do rastro e engorda o
   diff.
6. **Proporcionalidade.** O conjunto de artefatos corresponde ao nível
   (`.ai/agent/level-policy.md`). Artefato que não reduz risco nem responde decisão é
   proibido — inclusive quando é fácil de gerar.
7. **Nenhum número inventado.** Nenhuma métrica, contagem ou medição entra em artefato sem
   ter sido executada. Métrica estimada é fabricação.
8. **Premissa registrada.** Onde o agente decidiu sem perguntar, a premissa está escrita e
   é contestável por quem lê.

## As três revisões — e por que não são a mesma coisa

Confundir as três é como um framework passa a parecer governado sem estar: o agente roda a
triagem automática, chama o resultado de "revisão" e o merge acontece sem que ninguém tenha
julgado o risco.

### AI Review — triagem automática

**O que é:** varredura automática em busca de defeito óbvio, violação de padrão
documentado, escopo estourado, artefato inconsistente com o estado.

**O que decide:** nada. Produz **achados**, prioriza o que olhar primeiro e reduz o custo da
revisão humana.

**Natureza:** é **triagem**. Achado da AI Review não aprova e não reprova um merge.

**E ela tem um modo, declarado.** Uma AI Review feita **na mesma sessão que implementou**
herda todas as premissas do autor, inclusive as erradas: ela não revisa, **relê**. O campo
`prs.<PR>.ai_review_mode` registra qual dos dois aconteceu, e a consequência dos dois é
deliberadamente **assimétrica**:

| Modo | O que é | Consequência no lint |
|---|---|---|
| `independent` | sub-agente **novo**, que recebe só o **prompt fixo** de `.ai/skills/ai-review.md`: o pedido literal, o plano e o diff, sem resumo do autor | exige **âncora** em `independence_evidence`; sem ela, **erro** |
| `self_reviewed` | modo **degradado**: mesma sessão que implementou. Válido quando não há mecanismo de sub-agente | **aviso**, sempre, e nenhuma flag o promove a erro |

**A partir do Level 2 a revisão roda sempre**, e o Level 1 fica de fora. Só é achado o que
uma sonda descartável confirmou — um comando, um teste ou um script que o revisor rodou —, e
o resto é nota. Há uma passada de correção e **nenhuma segunda revisão**: revisar de novo até
passar faz do revisor alguém que negocia com o autor.

Sem a segunda metade dessa tabela, **declarar independência sai mais barato que declarar a
verdade** — e foi exatamente o que aconteceu na linhagem de origem, onde `self_reviewed`
avisava e `independent` não emitia nada. O campo deixou de medir independência e passou a
medir coragem. Ver `docs/decisions/DEC-006-autor-nao-e-revisor.md`.

### PR Review — análise do diff contra o combinado

**O que é:** leitura do **diff** contra três referências: a **task** (o diff faz o que a
task pediu, e só isso?), o **contrato** (a borda pública mudou? quem consome foi
considerado?) e a **estratégia de teste** do repositório (o teste está no nível certo e
falha quando deveria falhar?).

**O que decide:** se o diff corresponde ao que foi combinado. Pode exigir mudança antes de
seguir.

**Natureza:** é **análise**, não julgamento final de risco.

### Human Review — decisão de merge

**O que é:** o humano responsável lê o que foi feito, julga o risco e decide.

**O que decide:** **o merge.** É a única das três que decide.

**Natureza:** é **decisão**, e é indelegável. A responsabilidade acompanha a decisão: quem
aprova o merge responde por ele.

## O que a revisão automática não substitui

Nenhuma quantidade de triagem automática substitui:

- **julgamento de produto** — se a mudança deveria existir;
- **decisão arquitetural final** — se o caminho escolhido é o que o sistema deve seguir;
- **aprovação de segurança** — se o risco de segurança, privacidade ou compliance é
  aceitável;
- **responsabilidade de merge** — quem responde pelo que entrou.

Essas quatro são humanas. Um agente que as declara cumpridas está parafraseando uma
aprovação que não houve, e isso é o modo de falha central contra o qual este framework foi
desenhado: a verificação que depende do que o agente escreve sobre si mesmo exige **âncora
externa** (issue, PR, run verificável) ou **comparação com dado capturado antes**
(baseline). Onde nenhuma das duas é possível, o limite é declarado — não coberto de
aparência.

## Situação nesta versão do framework

| Revisão | Existe como skill? | Situação |
|---|---|---|
| AI Review | **sim** — `.ai/skills/ai-review.md` | **nesta versão**, com modo e âncora de independência |
| PR Review | **sim** — `.ai/skills/pr-review.md` | **nesta versão**. É o insumo do **Gate 3** de `.ai/agent/human-gates.md` |
| Human Review | não é skill — é decisão humana | **o registro existe**, para os Gates 1, 2 e **3**: `.ai/skills/human-checkpoint.md` |

As três passaram a existir, e continuam sendo **três coisas diferentes**. A ordem é:
`ai-review` faz a triagem e declara em que modo a fez; `pr-review` compara o diff com a
task; e o **humano** decide o merge, no Gate 3, com as duas como material de apoio.

**Desde a `v2.0.0` as três moram em dois arquivos, e continuam sendo três.** A triagem e a
análise do diff são **blocos distintos** de `review-record-<PR-NNN>.md`, cada um com o seu
enum — `ai_review_recommendation` e `pr_review_decision` —, e a decisão de merge mora em
`approvals.md`, no Gate 3, lida de `human_checkpoints{}`. Juntar o **arquivo** não junta as
perguntas: nenhum valor de `Recomendação` e nenhum valor de `Decisão` aprova merge, e é o
guard de `WAITING_HUMAN_REVIEW -> MERGED_OR_ACCEPTED` que cobra o `CHK-NNN` de gate 3.

**O que mudou de fase para mecanismo foi a revisão, não a decisão.** O Gate 3 ganhou
mecanismo — e o mecanismo é o **registro** da decisão humana, com citação literal e âncora,
o mesmo dos Gates 1 e 2. Nenhuma das duas skills decide merge: `ok_for_human_review` diz que
a triagem terminou, e `approve` diz que o diff corresponde ao combinado. Quem responde pelo
que entrou é quem aprova.

**O Gate 4 (Learning) continua declarado e sem mecanismo** — ele nasce na F8, com o
closeout. Registrar `CHK-NNN` com `gate: "4"` cria um registro com o valor certo e o gate
ausente.
