# DEC-008 — métrica mede entrega, nunca pessoa; e nunca é gate

- **Status:** aceita
- **Data:** 2026-12-05
- **Versão que a implementa:** `v0.9.0`
- **Nível de mudança:** `fundacional-aditivo` (ver `EVOLUTION.md`)

> **Nota de numeração.** O roteiro desta fase pedia esta decisão como `DEC-007`. O número
> **já estava ocupado** por `DEC-007-preco-do-nivel-critico.md`, aceita na `v0.8.0` e citada
> no `CHANGELOG` e no payload. `CONVENCOES.md` §7 e `framework/agent/registry.md` dizem que
> **`DEC-` nunca é reutilizado**, então esta decisão nasce como `DEC-008`. É a **quarta**
> vez que a regra é exercida contra o próprio roteiro do framework — a `DEC-005` foi pedida
> como `DEC-004`, a `DEC-006` como `DEC-005` e a `DEC-007` como `DEC-006` —, e nas quatro a
> alternativa seria apagar o rastro de uma decisão já tomada.

## Contexto

Com o closeout, o framework passa a ter o único lugar em que uma entrega inteira está
medida: lead time, espera humana, custo em token, pedidos de mudança, regressões e dívida
convertida. É o momento em que a medição deixa de ser uma intenção e passa a existir em
disco, num arquivo morto imutável.

E é o momento em que ela fica perigosa, por três caminhos diferentes.

**O primeiro é o recorte por pessoa.** A tabela está logo ali: `request_changes` por
revisor, lead time por autor, token por quem conduziu a sessão. Nada no dado impede o corte,
e o corte é a primeira coisa que alguém pede ao ver a tabela. O problema não é privacidade
abstrata — é de **incentivo**: medição que recorta por pessoa muda o que as pessoas escrevem
no artefato que **produz** a medição. Um `request_changes` por revisor transforma a revisão
num número sobre quem revisa, e o caminho mais curto para melhorar aquele número é revisar
menos. O mesmo vale para `regressions_detected`: o jeito mais rápido de ter menos regressão
registrada é registrar menos regressão — e o framework inteiro depende de ela ser
registrada.

Esse framework tem um modelo de ameaça declarado (`CONVENCOES.md` §9): o adversário é o
próprio agente, que escreve o estado sobre o qual é avaliado. Medir **pessoa** a partir
daquele estado estende o mesmo conflito de interesse a quem revisa e a quem aprova.

**O segundo é o número sem fonte.** Métrica meia-medida é a pior forma de métrica, porque é
indistinguível da medida: `ci_green_first_try: true` lido do estado da **última** execução
responde uma pergunta diferente da que o campo faz, e ninguém volta para conferir de onde
veio. Na linhagem de origem o padrão do coletor era preencher o que não sabia com o valor
mais provável.

**O terceiro é a métrica como gate.** Uma tabela com números ao lado de um fluxo de entrega
atrai, por gravidade, a ideia de usá-la para decidir: "lead time acima de X bloqueia
release". No instante em que isso acontece, a medição passa a ser otimizada em vez de
observada, e o primeiro campo a mudar é o mais fácil de escrever.

## Decisão

**A métrica deste framework mede ENTREGA, nunca pessoa; declara a fonte de todo número;
imprime `null` onde não mediu; e nunca é gate.**

Em concreto, e nesta ordem de importância:

1. **Nenhum identificador de pessoa no bloco `metrics`.** Autor, revisor e aprovador não
   entram — nem como campo, nem como chave em qualquer profundidade, nem "anonimizados".
   Regra: `audit-no-person`, com executor. Eles continuam existindo no **closeout** e no
   **checkpoint**, que são documentos de entrega, e é lá que a responsabilidade mora.

2. **`null` é valor válido e significa "sem fonte".** Nunca interpolado, nunca estimado,
   nunca zero no lugar do vazio. O coletor (`framework/metrics/collect.sh`) sai `null` em
   todo campo que dependeria de `gh` quando `gh` não está disponível, **e declara o motivo na
   própria saída**.

3. **Todo número preenchido tem entrada em `sources`.** Regra:
   `metrics-source-required`, com executor. `null` **não** exige fonte: não há medição a
   creditar. É a mesma construção de `usage_log` no estado da entrega — o que distingue um
   número reportado de um número inventado é o campo que diz quem o reportou.

4. **`ci_green_first_try` sai `null` sempre que não houver fonte.** Não é inferido do estado
   da última execução. "Verde de primeira" é afirmação sobre a **primeira** execução, e a
   primeira não é derivável da última.

5. **Nenhum índice composto único.** Não existe score, nota ou selo da entrega. Lead time,
   custo e qualidade aparecem **sempre lado a lado**, nunca somados: o que importa é **qual
   dos três mudou**, e um índice composto esconde exatamente isso.

6. **Tendência só com `n >= 10` no level.** P50, P85 e overhead de governança só são
   calculados com dez entregas ou mais naquele level. Abaixo disso o relatório imprime os
   **dados crus** e a frase literal "amostra insuficiente para tendência", **sem
   narrativa**. Percentil sobre três entregas é aritmética correta sobre amostra que não
   descreve nada — e a narrativa em volta dele é a parte que as pessoas lembram.

7. **O relatório nunca é gate.** Nenhuma decisão de merge, fechamento ou release sai de
   `metrics`. Gate é `framework/agent/state-machine.md` e `framework/agent/human-gates.md`.

8. **A espera humana sai separada do lead time total.** Ela é a parte que o framework não
   acelera, e somá-la ao resto faz parecer que o processo é lento onde ele está apenas
   esperando uma decisão que é humana por desenho.

## Opções consideradas

| Opção | Rejeitada porque |
|---|---|
| Permitir recorte por pessoa "anonimizado" | num time pequeno a reidentificação é trivial, e o efeito sobre o incentivo é o mesmo com ou sem o nome |
| Permitir recorte por pessoa apenas para a própria pessoa | o dado existe no arquivo morto, que é compartilhado: "apenas para mim" é uma convenção de leitura, não uma propriedade do dado |
| Estimar o que falta e marcar como estimado | marca de estimativa é a primeira coisa que se perde ao copiar um número para um slide, e o número sobrevive à marca |
| Preencher o não medido com zero | zero é uma medição, e é a mais enganosa de todas: "zero regressão" e "não medi regressão" aparecem iguais |
| Omitir do JSON o campo não medido | campo ausente fica indistinguível de campo que o consumidor esqueceu de preencher, e o schema deixa de ser conferível |
| Inferir `ci_green_first_try` do último run | responde outra pergunta com a aparência de responder esta |
| Índice composto único, para "ter um número" | esconde qual das três dimensões mudou, que é a única informação acionável da tabela |
| Calcular P50/P85 sempre, declarando o `n` | o `n` ao lado não desfaz a leitura do percentil; declarar a amostra e ainda assim calcular é apresentar o número como se ele descrevesse algo |
| Usar o relatório como gate de release | a medição passa a ser otimizada em vez de observada, e o primeiro campo a mudar é o mais fácil de escrever |
| Exportar a métrica para dashboard | número que sai do repositório deixa o `sources` para trás, e volta como fato |

## Consequências

Positivas:

- a medição existe, é determinística e é **conferível**: todo número tem de onde veio;
- `null` passou a ser informação em vez de lacuna — "sem fonte" é a pergunta certa;
- a dívida convertida (follow-ups obrigatórios criados vs. fechados) virou número sem virar
  cobrança sobre pessoa;
- o arquivo morto é **imutável** depois do `closed_at`, com executor (`archive-immutable`),
  e correção de métrica é evento novo em vez de reescrita do valor.

Negativas aceitas:

- **O relatório é menos "apresentável".** Ele não tem um número grande no meio, não tem
  selo e não tem tendência na maioria dos levels. Isso é deliberado, e é o custo direto da
  decisão 6.
- **O relatório NÃO serve para comparar times.** É consequência da decisão 1 e é intencional:
  um relatório que comparasse times seria usado para comparar times, e a medição passaria a
  descrever o que as pessoas escrevem nos artefatos em vez do que acontece nas entregas.
- **Muitos campos ficarão `null` na prática.** `ci_green_first_try` em quase toda entrega, e
  todo campo dependente de `gh` nas máquinas sem ele. Uma tabela cheia de "sem fonte" parece
  um aparato que não funciona; é um aparato que não mente.
- **`metrics-source-required` afere a EXISTÊNCIA da fonte, nunca a veracidade dela.**
  `{"prs": "collect.sh"}` passa mesmo que o coletor nunca tenha rodado. O que reduz isso é o
  coletor imprimir o que coletou e o que não coletou, e a saída dele ser **copiada** em vez
  de digitada.
- **`audit-no-person` compara CHAVES, não valores.** Nome de pessoa escondido num valor de
  string não é pego: `{"prs": "collect.sh"}` e `{"prs": "@alguem"}` são indistinguíveis para
  a regra, e heurística de nome próprio produziria falso-positivo em `claude-code` e em todo
  id de modelo que `tokens_by_model` carrega.
- **`archive-immutable` nasce em AVISO e depende do histórico git do repositório filho.**
  Rebase, squash e import de histórico mudam a data do commit sem ninguém ter reescrito
  métrica nenhuma, e por isso o aviso é o alvo final dela — `--severity erro` não a promove.
- **Arquivo de registro que nenhum commit toca sai como NÃO AFERIDO**, nomeado na saída da
  camada 3. É o caso normal do closeout que acabou de gravar o registro e ainda não comitou;
  tratá-lo como violação reprovaria todo fechamento no instante em que ele acontece.

Todos os limites acima estão declarados em `framework/lint/rules.yaml`, em chaves
`limite_declarado_*`, e não em comentário de código.

## Aprovação

- **Quem:** xguerreiro
- **Quando:** 2026-12-05
- **Citação literal:** `@"/Users/guerreiro/developer/workspace/ai-delivery-framework/prompts/FASE-08-closeout-e-metricas.md" @"/Users/guerreiro/developer/workspace/ai-delivery-framework/prompts/CONVENCOES.md"`

> A citação acima é a decisão de **executar a fase**, transcrita da mensagem do usuário, e
> **não** é aprovação de conteúdo desta decisão técnica. O conteúdo foi escrito pelo agente
> que executou a fase, a partir do roteiro dela — e isso é exatamente a autoatestação que a
> `DEC-005` descreve. Declarado aqui em vez de disfarçado.
