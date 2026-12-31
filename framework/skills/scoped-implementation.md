---
skill: "scoped-implementation"
use_when: "Rota de implementação, com nível já classificado como 1 ou 2 e fronteira acordada. Nunca sem lista de arquivos permitidos."
loads: [".ai/agent/level-policy.md — completo só na carga completa do núcleo", ".ai/skills/verification.md", "a linha de fatia da mudança corrente"]
avoid_loading: ["docs/", ".ai/examples/", ".ai/deliveries/_archive/", "entregas que não a ativa", "skills de roteamento e classificação já executadas"]
---

# Skill: scoped implementation

## Objetivo

Executar uma mudança **dentro de uma fronteira declarada**, de modo que o conjunto de
arquivos tocados seja previsto antes e confrontado depois.

## Entrada mínima

- O objetivo da mudança em uma frase.
- A lista de **arquivos permitidos** — fechada.
- O que está **fora de escopo** — não vazio.
- O comando de verificação, executável.
- O **baseline** da verificação, capturado na árvore limpa (passo 0 de
  `.ai/skills/verification.md`).

Faltando a lista de arquivos permitidos ou o baseline, a skill **não** começa: pede o que
falta. Implementação sem fronteira não é implementação escopada — é mudança livre com nome
de task.

## Protocolo

1. **Declare os arquivos que serão tocados, antes de tocar.** A lista vai na mensagem, antes
   da primeira escrita. Declarar depois é descrever o que aconteceu, não se comprometer com
   uma fronteira.
2. **Confirme o baseline** capturado. Sem ele, chame `.ai/skills/verification.md` e capture
   agora, com a árvore ainda limpa.
3. **Implemente apenas o que o objetivo descreve**, dentro dos arquivos permitidos, seguindo
   os padrões com evidência levantados no discovery. Padrão marcado `acknowledged_debt` não
   é replicado.
4. **Não resolva problema fora de escopo.** Todo achado incidental — bug vizinho, código
   morto, nome ruim, teste ausente — vai para a lista de **achados incidentais** do
   relatório. **Achado incidental nunca é corrigido na mesma mudança sem autorização
   explícita do humano.**
5. **Se precisar tocar arquivo fora da lista**, pare antes de tocar. Duas saídas: pedir
   autorização nomeando o arquivo e o motivo, ou quebrar a task. Ampliar a lista por conta
   própria apaga o sentido de ter declarado uma.
6. **Rode a verificação** definida pela task, via `.ai/skills/verification.md`. Não troque o
   comando por um mais fácil de passar.
7. **Confira o orçamento de diff** do nível (`.ai/agent/level-policy.md`), contando arquivos
   realmente tocados. **Se exceder: pare** e escolha — propor a quebra da task, ou registrar
   a justificativa do estouro no relatório. Estourar em silêncio não é opção.
8. **Relate diff planejado × diff real.** Diferença entre os dois é o dado mais útil do
   relatório, inclusive quando é desfavorável.
9. **Feche a fatia num commit** que nomeia a entrega, a task e os REQ que ela fecha, em
   linhas próprias da mensagem:

   ```text
   Delivery: FEATURE-001
   Task: TASK-001
   Req: REQ-001
   ```

   `Req:` lista os REQ da coluna `REQ` da linha (no Level 2, que não tem spec, a linha
   `Req:` fica de fora). **Só depois do commit** a task vai para `done` no estado: commit é
   fato, nota é intenção (`.ai/agent/state-machine.md`, "Retomada").

## Saída esperada

- A lista de arquivos tocados, confrontada com a lista planejada.
- O resultado da verificação, por exit code, com baseline ao lado.
- Critérios de aceite, cada um com evidência.
- Achados incidentais registrados (`nenhum` é resposta válida).
- Arquivo tocado fora do planejado, se houver, com justificativa explícita.
- A seção `## Verificação — <TASK>` no formato do template (`intake.md` no Level 2,
  `planning.md` a partir do Level 3), e o commit da fatia, com o que mudou e as linhas
  `Delivery:`, `Task:` e `Req:`.

## Limites

- Não corrige achado incidental, por trivial que seja, sem autorização explícita.
- Não amplia a lista de arquivos permitidos por iniciativa própria.
- Não refatora "de passagem" nem reformata arquivo que a mudança só precisava ler.
- Não implementa Level 3 ou mais nesta versão do framework: a rota para antes.
- Não declara verificação verde por leitura da saída — o resultado é o exit code.
- Não inventa número: contagem de arquivos e de testes é medida, nunca estimada.
