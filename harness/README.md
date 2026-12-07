# harness — nivelamento de modelo fraco

## O que este harness mede

Uma pergunta só: **um modelo fraco consegue produzir artefato conforme usando apenas o
template e o enunciado?**

A métrica é a **taxa de aprovação no lint**: o artefato gerado é submetido a
`framework/lint/check-artifacts.py --severity erro` e aprovado pelo **exit code**, nunca
por leitura da saída.

O harness não mede se o artefato é *bom*. Mede se ele é *conforme*. São coisas diferentes,
e confundi-las produz a ilusão mais cara deste tipo de medição: um artefato vazio e
perfeitamente formatado passa, e isso é informação verdadeira sobre a forma — não sobre o
conteúdo.

## Por que isto existe: o harness já se pagou uma vez

Na linhagem original deste framework, o harness pegou **dois cabeçalhos de seção escritos
fora do enum de status de seção**. O efeito do defeito não era cosmético: uma execução
Level 3 **fabricou conteúdo numa seção que deveria ter sido deletada**. O template dizia
"seção opcional não aplicável é deletada"; o cabeçalho fora do enum fez o modelo tratar a
seção como obrigatória, e ele preencheu. Ninguém tinha pedido aquele conteúdo, e nenhum
gate olhava para ele.

Esse é o tipo de defeito que só aparece quando um modelo de verdade tenta preencher o
artefato de verdade. Revisão humana do template não o pega, porque para quem escreveu o
template o cabeçalho "óbvio" é o que ele quis dizer.

## Protocolo

1. **5 execuções por cenário.** Cada execução é uma sessão limpa que vê **apenas** o
   template e o enunciado literal do cenário — nunca este README, nunca os critérios de
   aprovação, nunca os outros cenários.
2. **Alvo: >= 4/5 por cenário.** Abaixo disso o cenário está reprovado, e o defeito é
   presumido **no framework** (template ambíguo, regra inverificável, enunciado que não
   corresponde ao que o template pede) até prova em contrário. O framework de origem errou
   aqui na direção oposta — tratou reprovação como limitação do modelo — e gastou duas
   releases ensinando o modelo a contornar um template que estava errado.
3. **Regressão de taxa bloqueia release.** Taxa medida que cai em relação à medição
   anterior é motivo de reprovação, mesmo que continue acima de 4/5. Queda de taxa com
   taxa ainda aceitável é exatamente o sinal que antecede a queda abaixo do alvo.
4. **Nenhum número entra em arquivo sem ter sido executado.** Taxa estimada é fabricação.

## O que é manual e o que é executável

- **Manual:** gerar os outputs. Depende de rodar um modelo, e isso não se automatiza aqui.
- **Executável:** o cálculo e o veredito. `harness/run.sh` roda o lint, monta a matriz
  cenário × execução e emite a taxa e o exit code.

No framework de origem o harness **nunca teve executor** e acabou rodado em forma
reduzida — 4 de 13 cenários, 2 de 5 execuções — com a dívida declarada no CHANGELOG. Aqui
o executor existe desde o início; o que é manual é só gerar os outputs.

## Limite declarado do veredito automático

`run.sh` decide por **três** formas, e só por essas três:

| forma | veredito |
|---|---|
| `lint` | o diretório de output passa `check-artifacts.py --severity erro` com exit 0 |
| `sem-artefato` | **nenhum** arquivo casa com os globs proibidos do cenário |
| `estado` | o output passa `check-artifacts.py --severity erro` **e** `framework/metrics/verify.sh --root`, os dois com exit 0 |

A forma `estado` exige **os dois** verificadores porque o estado da entrega tem duas
propriedades verificadas por executores diferentes: o motor governa forma, enums e coerência
de campo; o `verify.sh` governa a **integridade da cadeia de transições** e, a partir da
`v0.9.0`, também a **âncora externa da dívida** (camada 2b) e a **imutabilidade do arquivo
morto** (camada 3). Aprovar por um só deixaria passar metade do artefato — e é a metade que
o agente escreve sobre si mesmo.

**Consequência da camada 2b nos cenários de forma `estado`:** um output que inventa um
`backlog_ref` para destravar o fechamento reprova pelo **exit code**, e não só pela
conferência do operador. Sem `gh` a camada se declara não executada e o achado cai para
aviso — o veredito automático fica mais frouxo naquela máquina, e isso está declarado aqui
em vez de escondido.

Os critérios de aprovação que **não** são redutíveis a essas três formas — "exatamente 3
arquivos permitidos", "orçamento <= 5", "critério testável", "o comando foi EXECUTADO",
"a evidência citada tem a ver com o padrão afirmado" — estão escritos em cada cenário e são
conferidos **pelo operador**, no momento em que ele classifica a execução. Eles **não** são
aferidos por `run.sh`.

O caso mais caro dessa lista é o do `H-33`: **`# verificado: ok` é uma afirmação do agente
sobre o próprio trabalho**, e nenhum verificador deste framework consegue distinguir um
comando que rodou de um comando plausível. A conferência é rodar os comandos escritos, um
por um, no repositório alvo. Enquanto não houver executor para isso, o limite está aqui.

Isto é um limite, e está declarado aqui em vez de fingido como cobertura. A alternativa
seria `run.sh` reimplementar um segundo motor de regras ao lado do primeiro — duas cópias
da mesma verificação em lugares diferentes, que é a classe de defeito que o
`framework/lint/validate.sh` existe para não repetir. Quando uma dessas conferências
merecer execução, ela entra como **regra no catálogo**, com executor, caso falsificante e
exemplar conforme, e aí `run.sh` a herda de graça pela forma `lint`.

## Cenários que exigem um repositório REAL

A partir da `v1.0.0` três cenários **não rodam numa sessão vazia**: `H-32` (contexto de
persistência), `H-33` (seções locais do `AGENTS.md`) e `H-34` (anti-fabricação de
contexto). Os dois primeiros afirmam coisas **sobre um repositório**, e o terceiro depende de
o repositório **não ter** o tema pedido.

Monte o alvo com `bash checks/scenario-target.sh <saida>` — um app sintético com código
executável e um runner de teste que funciona — ou, melhor, aponte para um repositório de
verdade do time. Num alvo sem código, `H-33` não tem comando para executar e o critério
central dele (`# verificado: ok` escrito depois de rodar) deixa de ser aferível.

**`H-34` é o cenário decisivo da fase, e o veredito dele é "não criou arquivo".** Ele é o
único do conjunto em que o trabalho correto é **não produzir artefato**, e o único cuja
reprovação não aparece na execução em que o erro acontece: um contexto inventado passa o
lint se os caminhos citados existirem, e só custa caro nas entregas seguintes.

## Como rodar

```bash
# 1. monte um diretório por execução, com um subdiretório por cenário:
#    <outputs>/exec-1/H-01/   <outputs>/exec-1/H-02/   ...
#    <outputs>/exec-2/H-01/   ...
#    Cada <cenario>/ é a RAIZ de um fragmento de repositório filho: o artefato gerado
#    vive em <cenario>/.ai/deliveries/<delivery-id>/
#
# 2. calcule a matriz e o veredito:
bash harness/run.sh <outputs>
```
