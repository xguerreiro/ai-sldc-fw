# DEC-001 — Fundação e versionamento

- **Status:** aceita
- **Aprovada por:** xguerreiro (dono do repositório)
- **Data:** 2026-11-30
- **Nível de mudança:** fundacional
- **Versão de entrada:** v0.1.0

## Contexto

O AI SLDC Framework se distribui copiando arquivos para dentro de repositórios filhos.
O que esta decisão fixa — vocabulário, formato de estado, classes de propriedade de
arquivo, regra de versionamento — fica **caro de mudar** depois: cada correção posterior
na fundação custa bump MAIOR e um ciclo de upgrade em todo consumidor.

Três perguntas precisavam de resposta antes de qualquer comportamento de agente existir:

1. Qual é o piso do formato do estado da entrega, e o que acontece com estado em formato
   diferente?
2. Sobre qual eixo a tolerância de versão opera?
3. Como o framework acrescenta travas à própria fundação sem que o custo de endurecer
   seja igual ao custo de quebrar?

## Decisão

**1. `schema_version` tem piso `"1.0"` e não existe caminho de migração para versões
anteriores.** Não há estado em formato anterior a `1.0`, porque `1.0` é a primeira
versão publicada. Qualquer `schema_version` menor que `1.0` é achado de erro, nunca
candidato a migração. O mecanismo de migração existe no `install.sh`
(`migrations/<atual>_to_<nova>.sh`), mas nenhuma migração concreta é escrita para
versão que nunca existiu.

**2. A tolerância de versão tem eixo no estado da entrega, não numa lista de versões
aceitas.** Não existe conjunto de versões aceitas. Entrega **aberta** exige a
`schema_version` vigente; entrega **fechada ou congelada** mantém a MINOR em que foi
fechada e fica isenta das regras de contrato novo. A fonte única da versão vigente é uma
constante no verificador, confrontada com o template do estado por check automático
(check 1 de `framework/lint/validate-source.sh`).

**3. O nível de mudança `fundacional-aditivo` existe desde a origem.** Adição a arquivo
da fundação que não altera nem remove contrato existente — um guard novo, um campo
opcional com default seguro — exige decision-log e permite bump **MENOR**.

## Opções rejeitadas

- **Lista de `schema_version` aceitas** — produz matriz de compatibilidade que cresce a
  cada release e que ninguém mantém; a entrega fechada é o recorte natural da isenção.
- **Migração retroativa para formatos pré-`1.0`** — escreveria código de migração para
  um formato que nunca existiu em disco: custo real, cobertura zero.
- **Só três níveis de mudança (trivial/normal/fundacional)** — torna o custo de
  endurecer a fundação igual ao de quebrá-la, e o resultado previsível é que ninguém
  acrescenta guard.
- **`schema_version` declarada só no template** — deixa o verificador sem constante para
  confrontar, e a divergência entre o que o verificador exige e o que o template entrega
  passa a ser indetectável.
- **Versão vigente declarada em dois arquivos sem check** — foi exatamente assim que, em
  framework anterior, uma versão vigente se tornou duas.

## Consequências positivas

- A fundação é declarada congelada na **primeira** versão: o custo de mexer nela é
  conhecido antes de ser pago.
- Entrega fechada não é reaberta para satisfazer regra que não existia quando ela fechou.
- Acrescentar trava à fundação é barato (bump MENOR) e rastreável (decision-log
  obrigatório).
- A versão vigente tem um único dono em código, e a divergência é detectada por exit
  code.

## Consequências negativas

- **Entrega aberta atravessada por bump MAIOR precisa ser atualizada ou congelada** para
  seguir. Não há modo "tolerar por enquanto": é fail-closed por decisão.
- **O check 1 nasce em modo de ausência declarada.** Nesta versão nem o verificador nem
  o template existem; o check passa declarando o alvo ausente e só passa a morder quando
  os dois existirem. Isso é uma janela em que o check é verdadeiro por vacuidade, e está
  documentado no próprio check em vez de escondido.
- **`fundacional-aditivo` depende de julgamento humano** sobre o que é "não alterar
  contrato existente". A classificação errada produz bump MENOR para quebra real; o
  decision-log obrigatório é o que deixa rastro para corrigir.
- **Decidir a fundação antes de existir comportamento de agente** significa decidir com
  menos evidência de uso do que se teria depois. O preço aceito é esse; a alternativa
  medida (decidir depois) já foi paga em framework anterior e custou mais.
