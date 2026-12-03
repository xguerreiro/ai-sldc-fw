# DEC-003 — Estado da entrega em JSON e tolerância com eixo no estado da entrega

- **Status:** aceita
- **Aprovada por:** xguerreiro (dono do repositório)
- **Data:** 2026-12-03
- **Nível de mudança:** fundacional-aditivo
- **Versão de entrada:** v0.4.0

## Contexto

A F3 dá ao framework memória entre sessões: um artefato de estado por entrega, lido por
verificador. Três perguntas precisavam de resposta registrada antes de a primeira linha
existir, porque cada uma delas, respondida errado, custou releases na linhagem de origem.

1. **Em que formato o estado é escrito?**
2. **Quem lê o formato — uma dependência instalável, ou a stdlib?**
3. **O que torna uma entrega antiga isenta de uma regra nova?**

### O que a linhagem mediu sobre a pergunta 1

O estado da entrega nasceu em YAML, lido por um parser escrito à mão. Quatro rodadas de
verificação adversarial acharam **9 → 8 → 8 → 28** vias de evasão, e cada conserto abriu
furo novo. Todas as 28 eram **sintáticas**: aspas no valor, aspas na chave, mapa em *flow*
em vez de bloco, sub-mapa aninhado, escalar em bloco, separador de documento, TAB,
indentação inconsistente.

Nenhuma delas é um defeito de lógica de governança. São todas o mesmo defeito: um parser
artesanal reimplementando mal uma gramática grande.

### O que a linhagem mediu sobre a pergunta 3

A tolerância de schema foi escrita com eixo na **idade do schema**: um conjunto de versões
aceitas ("aceita qualquer 3.x"). O conjunto cresceu a cada bump. O resultado é previsível e
foi observado: a tolerância virou **permanente por acumulação**, e nenhuma entrega jamais
foi obrigada a acompanhar o contrato vigente.

No mesmo território, o campo que concedia isenção era lido **antes** dos campos que dizem
se o arquivo faz sentido. Trocar um único valor (`final_status: null` → `frozen`) silenciava
**seis** travas de uma vez, com o `status` ainda em `IMPLEMENTING_TASK`.

## Decisão

**1. O estado da entrega é JSON, lido com `json.load`.** A instância é
`.ai/deliveries/<delivery-id>/delivery-state.json`. O esqueleto canônico vive num bloco
` ```json ` de `framework/templates/delivery-state.md` e é a **fonte única dos enums** dos
campos que declara, extraídos com `json.loads` e `split("|")` — nunca com regex.

Razão: JSON tem **exatamente uma** forma de escrever cada construto, e `json.load` é
stdlib, exato e **já fail-closed** — entrada que ele não entende levanta exceção, nunca
devolve estrutura parcial em silêncio. A troca de formato removeu **292 linhas** de código
de leitura e eliminou a categoria inteira das 28 vias de evasão.

**2. Dependência externa de parser é rejeitada.** `PyYAML` e equivalentes estão fora,
inclusive "só no CI".

Razão: trocaria um problema de **correção de código** por um problema de **distribuição**,
num framework que se instala **copiando arquivos**. O custo não desaparece; ele muda de
lugar e piora — um repositório filho sem a dependência passa a ter gate que não corre, e
gate que não corre é pior do que gate que não existe, porque declara conformidade sobre
verificação nenhuma.

Consequência aceita: o framework nunca lê YAML. O catálogo de regras tem **nome** `.yaml` e
**conteúdo** JSON, que é YAML válido para quem o lê como YAML e é lido aqui com `json.load`,
sem uma linha de parser artesanal.

**3. Três travas de leitura, cada uma vinda de defeito medido.** O leitor único do estado:

- usa `object_pairs_hook` que **acusa chave duplicada** no mesmo escopo. `json.load`
  sozinho fica com a última em silêncio. Esta trava existiu na linhagem, foi **perdida**
  numa troca de formato sob a premissa escrita no código de que "JSON a torna
  desnecessária", e teve de ser restaurada;
- usa `parse_constant` que **recusa** `NaN`, `Infinity` e `-Infinity`. São literais que
  `json.load` aceita por padrão e nenhum schema deveria;
- valida **forma antes de conteúdo**. Container esperado como objeto que vem como escalar é
  achado. Na origem, `"CHK-001": "pending"` deixava o container não-vazio e a lista de
  obrigatórios vazia, e **seis** regras silenciavam de uma vez.

**4. A tolerância tem eixo no ESTADO DA ENTREGA, não na idade do schema.**

| Estado da entrega | `schema_version` exigida | Regras de contrato novo |
|---|---|---|
| aberta (`final_status` nulo, ausente ou fora do enum) | a **vigente** | aplicam-se integralmente |
| `closed` ou `frozen` | a MINOR em que foi fechada | **isenta** |

**Não existe conjunto de versões aceitas.** Entrega concluída não é reaberta para satisfazer
uma regra que não existia quando ela foi fechada; entrega **aberta** acompanha o contrato
vigente, porque ela ainda vai produzir mudança.

**5. As regras se dividem em duas classes de isenção, e a ordem de validação é contrato.**

- `progressao` — existe para impedir que a entrega **avance** sem gate. Silencia em entrega
  fechada, porque entrega parada não avança.
- `integridade` — **nunca** silencia.
- **Ausência de declaração significa `integridade`**: default fail-closed.
- `status` e `level` são validados **ANTES** de qualquer avaliação de isenção.
- **Valor desconhecido em `final_status` não concede isenção nenhuma.** Só os valores do
  enum concedem.

**6. Piso `1.0`, sem migração.** `1.0` é a primeira versão do schema do estado nesta
linhagem. Não existe estado em formato anterior e **não há script de migração para versões
inexistentes**. `schema_version` menor que `1.0` é achado de erro, nunca candidato a
migração.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Manter YAML com parser artesanal endurecido | Quatro rodadas de endurecimento produziram 9, 8, 8 e 28 vias de evasão. A quinta rodada não tem razão para ser diferente: o problema é a gramática, não o cuidado de quem escreve o parser |
| YAML com `PyYAML` | Troca correção de código por problema de distribuição num framework que instala copiando arquivos. Filho sem a dependência fica com gate que não corre |
| TOML com `tomllib` (stdlib em 3.11+) | Elevaria o piso de Python para 3.11 e não é escrevível por `json.dump`: o estado é **escrito** por agente, e escrever TOML corretamente exige serializador que a stdlib não tem (só leitor) |
| Conjunto de `schema_version` aceitas | Cresce a cada bump e torna a tolerância permanente por acumulação. Foi medido na origem |
| Isenção como interruptor único (`final_status` desliga tudo) | É exatamente o defeito medido: um campo trocado silenciava seis travas, com a entrega ainda avançando |

## Consequências

- O estado tem **um** lugar canônico e **um** formato. Estado fora do lugar, ou em formato
  não-JSON, bloqueia nos **dois** lados: o instalador recusa e o lint emite erro. Na origem
  isso era aviso no instalador e **silêncio** no lint.
- Dez regras novas nascem em `contrato_novo` (`erro`), todas com executor, caso falsificante
  e exemplar conforme.
- `framework/metrics/verify.sh` implementa **só a camada 1** (offline, integridade da
  cadeia de transições). As camadas 2 (âncora externa via `gh`) e 3 (imutabilidade do
  arquivo morto) estão nomeadas como **inexistentes** e chegam na F8. Na origem as camadas
  2 e 2b deste mesmo script são código morto: fazem `grep` em sintaxe YAML sobre um arquivo
  JSON, com uma regra `severity: erro` delegando para elas.
- A versão vigente do schema passa a ter **três** declarações possíveis — constante do
  motor, esqueleto do template e este registry — e as três são confrontadas pelo check 1 de
  `validate-source.sh`. Sem o confronto, uma versão vigente se torna duas; na origem virou
  três.
