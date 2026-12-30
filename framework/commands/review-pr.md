# review-pr — revisar o PR antes da decisão humana

> Documentação de superfície para o humano. A lógica está em
> `.ai/agent/delivery-router.md` (intenção "revisar PR") e em
> `.ai/skills/ai-review.md` e `.ai/skills/pr-review.md`; este arquivo não decide nada.

## Quando usar

Quando existe PR descrito e você quer as duas partes do registro que preparam a **sua** decisão de
merge: a triagem ampla e a análise do diff contra a task.

## Exemplo de uso em linguagem natural

```text
revisa o PR-001
```

```text
o diff está dentro do escopo da task?
```

```text
passa a AI review antes de eu olhar
```

## Comportamento esperado

- **Produz DUAS PARTES do mesmo arquivo, de propósito.** Em
  `review-record-PR-NNN.md`, a parte de **triagem** vai de `Modo de revisão` a
  `Recomendação`, e a de **análise do diff** contra a task, o contrato e os testes vai de
  `Escopo revisado` a `Decisão`. São perguntas diferentes, e fundi-las numa resposta só
  apaga a diferença — o arquivo é um, as seções são separadas, e cada uma tem o seu enum.
  Até a `v1.1.0` eram dois arquivos; o que a consolidação juntou foi o **arquivo**, nunca as
  perguntas.
- **Declara em que modo a triagem foi feita.** `independent` (sessão ou sub-agente novo) ou
  `self_reviewed` (mesma sessão que implementou, modo degradado). A partir do Level 2 a
  revisão roda sempre, com o prompt fixo da skill, e declarar é **obrigatório**.
- **`independent` exige âncora.** Id de sub-agente, link de run, ou timestamp de sessão
  distinta. Sem ela, é **erro** — independência declarada sem âncora é indistinguível de
  independência afirmada.
- **`self_reviewed` sai em aviso, e é um modo válido.** O que o framework recusa é o
  degradado **silencioso**, não o degradado. Declarar a verdade não custa mais que declarar
  independência que não houve, e isso é estrutural: o aviso não é promovido a erro por
  nenhuma opção de severidade.
- **Decide com um único valor do enum**, em cada artefato. Dois valores na linha é
  reprovação: quem lê não sabe qual deles vale.
- **Para e te apresenta.** O merge é **seu** — é o Gate 3.

## O que ele não faz

- **Não aprova merge.** `ok_for_human_review` diz que a triagem terminou; `approve` diz que
  o diff corresponde ao combinado. Nenhum dos dois é o merge.
- **Não revisa sem o diff.** Sem o diff disponível, a revisão **não acontece**, e ele
  reporta isso em vez de ler a descrição do PR no lugar do código.
- **Não conserta o que achou.** Achado é reportado; a correção é outra passada.
- **Não inventa âncora.** Âncora fabricada é pior que âncora ausente, porque a ausência é
  visível.

## Por que o modo da revisão é um campo, e não uma frase

Uma AI Review feita **na mesma sessão que implementou** herda todas as premissas do autor,
inclusive as erradas: ela não revisa, **relê**. E o artefato produzido tem a mesma forma nos
dois casos — é por isso que o modo é **campo do estado**, com consequência, em vez de
observação na prosa. Ver `docs/decisions/DEC-006-autor-nao-e-revisor.md` no repositório do
framework.
