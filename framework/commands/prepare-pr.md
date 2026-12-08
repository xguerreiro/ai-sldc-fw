# prepare-pr — montar o PR da entrega

> Documentação de superfície para o humano. A lógica está em
> `.ai/agent/delivery-router.md` (intenção "preparar PR") e em
> `.ai/skills/pr-preparation.md`; este arquivo não decide nada.

## Quando usar

Quando as tasks que vão juntas já estão prontas e você quer o PR **descrito** — o que muda,
o que entra, o que ele garante e o que ele não garante.

## Exemplo de uso em linguagem natural

```text
prepara o PR da TASK-001 e da TASK-002
```

```text
monta a descrição do PR
```

```text
o que entra no PR?
```

## Comportamento esperado

- **Confere o pré-requisito antes de montar.** Todas as tasks do PR em `done`, baseline
  capturado, e **nenhuma** regressão sem resolução. Faltando qualquer um, ele **para e
  reporta** em vez de montar o PR sobre uma entrega que não terminou.
- **Declara o PR no estado**, em `prs{}`, com a lista de tasks e
  `human_review_required: true`.
- **Escreve o que o PR NÃO garante.** Essa seção vazia é reprovação: todo PR deixa algo de
  fora, e o que não foi declarado como fora de garantia é lido como garantido.
- **Declara o breaking change com os consumidores verificados.** "Não quebra nada" só vale
  acompanhado de quem consome — a lista, ou a referência à tabela de consumers de
  `planning.md`.
- **Escreve "Como verificar" com comando executável**, o mesmo que o baseline usou. Não
  "rodar os testes".

## O que ele não faz

- **Não revisa o PR que acabou de montar.** Preparar e revisar são duas coisas, e a segunda
  é `review-pr`. Quem monta tem a narrativa de quem montou, e revisar com ela na mão troca a
  pergunta "o que este diff faz?" pela pergunta "o diff confirma a descrição?".
- **Não inventa número.** Contagem de arquivos e exit code vêm do relatório de
  implementação, que os mediu.
- **Não aumenta o PR.** Task que não está na lista não entra porque "já estava pronta".
- **Não declara como o PR foi revisado.** `ai_review_mode` e `independence_evidence` são
  escritos pela AI Review, e só por ela.
