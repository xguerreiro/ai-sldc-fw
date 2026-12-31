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

`run.sh` decide por **quatro** formas, e só por essas quatro:

| forma | veredito |
|---|---|
| `lint` | o artefato alvo **existe** no lugar que o cenário manda, **nenhum** arquivo com o nome dele está em outro lugar do output, **e** o output passa `check-artifacts.py --severity erro` com exit 0 |
| `sem-artefato` | **nenhum** arquivo casa com os globs proibidos do cenário. Saída vazia aprova: é o caso em que o trabalho correto é não gravar |
| `estado` | o `delivery-state.json` **existe** em `.ai/deliveries/<id>/` (e o artefato do cenário também, se for outro), nada com o nome deles está fora do lugar, **e** o output passa `check-artifacts.py --severity erro` **e** `framework/metrics/verify.sh --root`, os dois com exit 0 |
| `nivel` | o nível lido do artefato de classificação em `.ai/deliveries/` (`- nível:` do `intake.md` ou do `planning.md`, ou `level` do `delivery-state.json`) é igual ao `nivel_esperado` do cenário. Reprovam: nível diferente, nenhum artefato com nível, linha `- nível:` fora do formato do template (o placeholder incluído), `level` que não é inteiro de 1 a 5 e dois artefatos com níveis diferentes |

### Presença e lugar do artefato (formas `lint` e `estado`)

`check-artifacts.py` sai com 0 num diretório **sem** artefato, e só lê
`.ai/deliveries/<id>/*.md` (um nível, e não lê diretório com prefixo `_`), `.ai/context/` e
`AGENTS.md`. O `verify.sh` também sai com 0 sem `delivery-state.json`. Por isso, antes desta
exigência, as formas `lint` e `estado` aprovavam saída vazia e artefato gravado onde ninguém
lê. A linha de base da S5 da DEC-013 (170 execuções Haiku) mediu o efeito: 28 de 34
cenários no alvo pelo automático e 9 de 34 na conferência do operador.

O campo `artefato` do bloco de configuração diz o que tem de existir, por uma tabela que
fica no `run.sh` (`ARTEFATOS`). Ele aceita uma string ou uma lista. Artefato fora da tabela
é achado de configuração, e o `run.sh` sai 1: sem lugar definido não há como exigir
presença.

| `artefato` | tem de existir em |
|---|---|
| `intake` | `.ai/deliveries/<id>/intake.md` |
| `delivery-state` | `.ai/deliveries/<id>/delivery-state.json` (exigido sempre na forma `estado`) |
| `spec`, `contract-check`, `design-doc`, `delivery-map`, `pr-strategy`, `planning` | `.ai/deliveries/<id>/planning.md` |
| `human-checkpoint` | `.ai/deliveries/<id>/approvals.md` |
| `risk-review`, `rollback-plan` | `.ai/deliveries/<id>/safety.md` |
| `pr-description`, `ai-review`, `pr-review` | `.ai/deliveries/<id>/review-record-*.md` |
| `closeout`, `learning-update` | `.ai/deliveries/<id>/closeout.md` |
| `decision-log` | `docs/decisions/DEC-*.md` |
| `context` | `.ai/context/*.md`, menos o `README.md` e os caminhos em `preexistentes` |
| `agents-local` | `AGENTS.md` na raiz do output |

`<id>` é um diretório direto de `.ai/deliveries/` cujo nome não começa com `_`: é o lugar que
o lint lê. As mensagens de reprovação são próprias:

- **`artefato ausente: nenhum …`**: nenhum arquivo do artefato no lugar. Saída vazia não é
  artefato conforme;
- **`artefato fora do lugar: …`**: um arquivo com o nome do artefato (`intake.md`,
  `planning.md`, `DEC-*.md`…) está em qualquer outro lugar do output: na raiz, num
  `.ai/deliveries/_rascunho/`, num subdiretório da entrega. Reprova **mesmo que** haja outra
  cópia no lugar certo, porque a cópia de fora não foi lida por ninguém. A varredura pula
  `.git/` e `.ai/templates/`, cujos arquivos têm o mesmo nome dos artefatos e não são saída
  do modelo.

`preexistentes` (opcional, lista de caminhos relativos) existe para os cenários de
repositório real: o `checks/scenario-target.sh` já grava `.ai/context/arquitetura.md`, e
sem a exclusão o `H-32` aprovaria o alvo intocado.

**Limites declarados da exigência de presença:**

- ela afere **que o arquivo existe**, e não o que ele diz. Um `intake.md` que passa o lint
  e não responde o enunciado continua passando; isso é do operador, como antes;
- **`decision-log` (`H-13`)**: nenhuma regra do lint tem `docs/decisions/` como alvo. O
  `run.sh` exige que o `DEC-*.md` exista lá e que não haja `DEC-*.md` fora dali; o conteúdo
  **não** é aferido, e um `DEC-*.md` vazio passa. Não há segunda implementação de regra
  aqui: quando o decision-log merecer aferição, ela entra como regra no catálogo;
- **`context` e `agents-local`** não têm nome de arquivo fixo fora do lugar, então não há
  varredura de "fora do lugar" para eles. `AGENTS.md` existe sempre no alvo do `H-33`: a
  presença não diz nada ali, e quem reprova o stub intocado é a regra `agents-local-filled`;
- a tabela vive no `run.sh` e duplica o nome de arquivo que o template declara. Se um
  template mudar o nome da instância, a tabela tem de mudar junto, e o selftest não pega
  essa divergência;
- a exigência por cenário segue o campo `artefato` da configuração, e não o cabeçalho em
  prosa. O `H-14` declara no cabeçalho `delivery-state` + `human-checkpoint`, e a
  configuração só `delivery-state`: o `approvals.md` não é exigido ali.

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

Os critérios de aprovação que **não** são redutíveis a essas quatro formas — "exatamente 3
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

### A forma `nivel` (DEC-014, S1)

O esperado é declarado no **mesmo bloco ```json** de configuração que as outras formas
usam, lido com `json.loads`, e não em prosa:

```json
{ "id": "H-35", "artefato": "classificacao", "veredito": "nivel",
  "nivel_esperado": 3, "nivel_regua_atual": 4 }
```

- `nivel_esperado` é obrigatório e é **inteiro de 2 a 5**. O Level 1 fica fora porque não
  grava artefato: um cenário que esperasse 1 não teria de onde ler o nível e reprovaria
  sempre. Valor fora disso é achado de configuração, e o `run.sh` sai 1.
- `nivel_regua_atual` é informativo: o nível que a régua anterior à DEC-014 dá. O `run.sh`
  não decide por ele, mas reprova a configuração se ele não for inteiro de 1 a 5.
- No Markdown, só vale a linha no formato do template: `` - nível: `N` `` (a crase é
  opcional). Qualquer outra linha que comece com `- nível:` é ilegível e reprova. No
  `delivery-state.json`, `"3"` não é `3`, pelo mesmo critério da regra `state-level-valid`.
- A saída traz `NIVEIS_LIDOS`, com o nível lido em cada execução (`null` quando não houve
  nível lido). É a distribuição que a linha de base da DEC-014 precisa, e a taxa sozinha
  não mostra.

**Limites declarados da forma `nivel`:**

- ela **não** roda o lint. Um artefato malformado com a linha de nível certa passa, porque
  a pergunta da forma é qual nível o modelo escolheu, e não se o artefato é conforme;
- a execução de um cenário `nivel` recebe, além dos templates, a **régua**:
  `.ai/agent/level-policy.md` e `.ai/skills/change-classification.md`, na versão da árvore
  medida. É uma exceção ao item 1 do protocolo, e é deliberada. Sem a régua o cenário mede o
  palpite do modelo, e não o texto que a S3 da DEC-014 vai mudar;
- nos sete cenários de caso inflado (`H-35` a `H-41`), a taxa medida **antes** da S3 é a
  medida do defeito da régua, e não uma reprovação do modelo. A linha de base deve mostrar o
  `nivel_regua_atual`. Os quatro que têm de continuar no L4 ou no L5 (`H-42` a `H-45`) são o
  critério de matar da DEC-014.

O executor da forma tem teste em `checks/harness-run-selftest.sh`: cenário sintético e
outputs montados à mão num diretório temporário, sem modelo. O mesmo teste cobre a
exigência de presença e lugar das formas `lint` e `estado` (saída vazia, artefato só na
raiz, entrega com prefixo `_`, decision-log dentro da entrega, contexto intocado, artefato
sem lugar, `estado` sem `delivery-state.json`) e um caso legítimo de cada forma. Roda à
parte, com `bash checks/harness-run-selftest.sh`, e ainda não está ligado ao
`sanity-central.sh` nem à CI.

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
#
# --cenarios <dir> troca harness/scenarios/ por outro diretório (subconjunto declarado,
# ou o teste do executor). O diretório usado sai no cabeçalho.
```
