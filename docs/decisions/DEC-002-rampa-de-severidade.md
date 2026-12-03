# DEC-002 — Rampa de severidade das regras de lint

- **Status:** aceita
- **Aprovada por:** xguerreiro (dono do repositório)
- **Data:** 2026-12-03
- **Nível de mudança:** fundacional-aditivo
- **Versão de entrada:** v0.3.0

## Contexto

A F2 traz o aparato de enforcement: catálogo de regras, motor que as executa, suíte
adversarial e medição de furo. Com o motor existindo, uma pergunta que antes era retórica
passa a ter consequência imediata: **com que severidade uma regra nasce?**

As regras desta fase não têm todas a mesma origem, e tratá-las igual produz dano nos dois
sentidos.

- Algumas são **portadas**: existiam como prosa em artefato de agente ("não preencha seção
  com N/A", "use os esquemas de ID do registry") e agora viram código. Há repositório que
  já instalou o framework e tem artefato escrito sob a versão em prosa. Nascer em `erro`
  reprova retroativamente trabalho que estava conforme a regra como ela era publicada.
- Outras são **contrato novo**: `task-card-allowed-files`, `report-baseline`,
  `context-pattern-evidence` e as demais nascem agora, junto com o executor. Não existe
  artefato legado escrito sob uma versão anterior dessas regras, porque não existe versão
  anterior delas.

A segunda pergunta, que é onde a linhagem anterior se machucou: **o que promove uma regra
de `aviso` para `erro`?**

## Decisão

**1. Regra portada da prosa para código nasce em `aviso`.** Classe `portada` no catálogo,
com `vigencia_erro` apontando esta decisão. A rampa é obrigatória, não opcional: a regra
roda, acusa e não bloqueia.

**2. A promoção a `erro` depende de GATILHO DE EVIDÊNCIA, não de versão anunciada.** O
gatilho é uma **lista de não-conformidades colhida em entregas reais** — artefatos de
repositórios que instalaram o framework, com a regra rodando em `aviso`. Sem essa lista,
a regra não é promovida, mesmo que a versão "prevista" para a promoção já tenha saído.

Prazo por versão é data de calendário vestida de critério. Chega a versão, ninguém colheu
evidência nenhuma, e a escolha passa a ser entre quebrar quem não foi avisado ou adiar — e
adiar ensina que o prazo declarado não vale, o que é pior do que não ter prazo.

**3. Regra de contrato novo nasce e permanece em `erro`.** Classe `contrato_novo`, e a
variável `SEVERIDADE_PORTADAS` de `framework/lint/validate.sh` **não a governa**. Não há
legado a rampear: rampear um contrato que nasce agora é dar carência a ninguém.

**4. A severidade pretendida e a realidade da execução são campos distintos e confrontados.**
`severity` descreve a consequência pretendida; `executado_por` descreve quem aplica a regra
de facto. Regra **sem** `executado_por` é **declarativa** e nunca pode ser citada como
gate. A combinação `severity: erro` **sem** `executado_por` é recusada pelo check 5 de
`framework/lint/validate-source.sh` — é a regra constitucional desta fase.

**5. A classe `portada_aviso` existe para o caso em que `aviso` é o alvo final.** Regra que
roda em código e cuja consequência pretendida é permanentemente `aviso` não declara
`vigencia_erro`: declarar rampa para onde não se quer chegar é contradição, e o check 5 a
recusa.

## Opções rejeitadas

- **Tudo nasce em `erro`.** Reprova retroativamente artefato que estava conforme a regra
  como ela era publicada em prosa, e o custo cai em quem adotou o framework cedo —
  exatamente o oposto do incentivo desejado.
- **Tudo nasce em `aviso`.** Dá carência a contrato que nasce agora, e a experiência da
  linhagem anterior é que regra que nasce em `aviso` sem gatilho de promoção **morre em
  `aviso`**. O resultado seria a F2 entregando dezesseis regras e zero gates.
- **Promoção por versão anunciada** ("vira `erro` na v0.5.0"). Já descrito acima: é prazo,
  não critério. A linhagem anterior anunciou promoções por versão e a versão passou com as
  regras intactas em `aviso`.
- **Severidade decidida caso a caso no momento da promoção, sem classe no catálogo.**
  Deixa a política implícita no julgamento de quem mexe no arquivo naquele dia, e o
  catálogo perde a capacidade de ser confrontado por check: não há o que comparar com a
  tabela do motor.
- **Campo único "severidade real"**, fundindo `severity` e `executado_por`. Apaga
  justamente a distinção que a regra constitucional precisa enxergar — a regra que se
  apresenta como gate e não corre.

## Consequências positivas

- Quem adotou o framework cedo não é reprovado retroativamente por regra que mudou de
  forma embaixo dele.
- Contrato novo tem gate de verdade desde o primeiro commit, com executor, caso
  falsificante e exemplar conforme na mesma entrega.
- A promoção fica atrelada a dado colhido, e o dado é externo ao agente que escreve a
  regra: não é o verificador declarando que está na hora.
- A desonestidade de catálogo mais antiga da linhagem (`severity: erro` sem executor)
  passa a ser **impossível de taguear**, não apenas desaconselhada.

## Consequências negativas

Declaradas, porque são reais e aceitas:

- **Durante a rampa, uma entrega pode fechar com não-conformidade de regra `portada` e só
  ser reprovada depois da promoção.** O artefato fecha com um `aviso` que ninguém leu, a
  regra é promovida meses depois, e a entrega — já encerrada — passa a estar em
  não-conformidade retroativa. A mitigação é a regra de isenção do registry (entrega
  fechada ou congelada mantém a MINOR em que fechou e fica isenta das regras de contrato
  novo), mas a janela existe e não é fechada por esta decisão.
- **O gatilho de evidência pode nunca ser disparado.** Se nenhum repositório real instalar
  o framework e gerar artefato, não há evidência a colher, e as regras `portada` ficam em
  `aviso` por tempo indeterminado. Esta decisão não cria um prazo de segurança de
  propósito — e o preço é que a ausência de adoção vira ausência de endurecimento.
- **`SEVERIDADE_PORTADAS` é uma variável única para duas classes.** Promover uma regra
  `portada` sem promover as outras exige mexer no catálogo regra por regra, não na
  variável. A variável é o botão grosso; o catálogo é o fino.
- **A classificação de uma regra como `portada` em vez de `contrato_novo` depende de
  julgamento humano** sobre o que já existia em prosa. Classificação errada dá carência a
  contrato novo; o catálogo versionado e o check 5 são o que deixa rastro para corrigir.
