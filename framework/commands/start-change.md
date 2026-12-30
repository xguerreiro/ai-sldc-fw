# start-change — iniciar uma mudança

> Documentação de superfície para o humano. A lógica está em
> `.ai/agent/delivery-router.md` e nas skills que ele carrega; este arquivo não decide nada.

## Quando usar

Quando você quer uma mudança no código e ainda não sabe (ou não quer pensar) o tamanho
dela. É o ponto de entrada normal: discovery, classificação e a decisão de seguir ou parar
acontecem aqui.

## Exemplo de uso em linguagem natural

```text
Preciso adicionar um campo opcional "tags" no retorno do endpoint de pedidos.
```

```text
Corrija a mensagem de log do módulo de importação — está com erro de digitação.
```

O atalho `iniciar mudança` existe e é equivalente. Linguagem natural continua válida e é o
caminho principal.

## Comportamento esperado

- Carrega o conjunto mínimo da etapa: `AGENTS.md`, o roteador, a política de carregamento e
  a política de níveis.
- Faz **discovery mínimo**, citando caminho de arquivo real em cada afirmação sobre o
  repositório.
- **Classifica** a mudança em Level 1 a 5, com os gatilhos de escalada avaliados um a um.
- Pergunta **apenas** o que muda contrato, regra de negócio, risco, rollout/rollback ou
  divisão do trabalho — e nada além disso.
- **Level 1:** segue direto para a mudança e o resumo, **sem gerar artefato**.
- **Level 2:** escreve a linha de fatia no `intake.md`, com arquivos permitidos em lista
  fechada e fora de escopo não vazio.
- **Level 3 ou mais, ou presença de contrato, schema, segurança, dado sensível ou operação
  crítica:** **para e reporta** — nomeia o nível, nomeia o que falta nesta versão instalada,
  descreve o caminho que existiria e diz o que ficaria descoberto. Não planeja e não
  implementa.
- Captura o **baseline** da verificação na árvore limpa antes de qualquer alteração.
