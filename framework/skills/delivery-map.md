---
skill: "delivery-map"
use_when: "Level 4 e 5, depois da spec e do design e ANTES do fatiamento. A entrega tem mais de uma fase observável, ou tasks que podem rodar em paralelo."
loads: [".ai/templates/planning.md#Fases", ".ai/templates/planning.md#Checkpoints", ".ai/templates/planning.md#Estratégia de verificação", ".ai/templates/planning.md#Critério de conclusão", ".ai/templates/planning.md#Riscos da entrega", ".ai/templates/planning.md#Tasks paralelas", ".ai/deliveries/<delivery-id>/planning.md", ".ai/agent/human-gates.md#Resumo"]
avoid_loading: ["código fonte", "relatórios de implementação", ".ai/examples/", "entregas que não são a ativa"]
---

# Skill: mapa da entrega

## Objetivo

Dizer **em que ordem a entrega passa a funcionar**, e o que precisa ser verdade para ela ser
fechável. O artefato responde quatro perguntas: quais são as fases, o que **cada uma** torna
observável, onde ficam os checkpoints, e qual é o **critério de conclusão verificável**.

A instância se chama **`delivery-map.md`** e vive em
`.ai/deliveries/<delivery-id>/planning.md`.

## Entrada mínima

- A **spec** da entrega, com os `REQ` declarados.
- O **design doc**, que já nomeou os componentes afetados.
- A **classificação**: nível, risco e os gatilhos de escalada — é ela que diz se há
  scheduler, fila ou migração, e portanto onde cabe um Gate 2.

## Protocolo

1. **Defina as fases pelo que cada uma torna OBSERVÁVEL**, nunca pelo que ela "prepara".
   Fase cuja entrega observável é "a base está pronta" não é fase: é a primeira metade de
   uma. O critério é duro de propósito — se ninguém consegue olhar o sistema e dizer que a
   fase aconteceu, a fase não existe.
2. **Declare a dependência entre fases, nomeando-a.** `Depende de` com o nome de outra fase,
   ou `nenhuma`. Dependência não declarada é dependência que o merge descobre.
3. **Agrupe as tasks simultâneas, e só então confira a disjunção.** Tasks paralelas têm
   **arquivos permitidos disjuntos** e nenhuma dependência entre si. A disjunção é conferida
   nas **linhas de fatia**, lendo os arquivos permitidos de cada uma — nunca na coluna que
   este artefato preenche.

   A regra `delivery-map-parallel-disjoint` cobra exatamente isso: ela lê os cards e acusa o
   grupo cujas tasks declaram o mesmo arquivo. Escrever `sim` na coluna não satisfaz nada — é
   a declaração do avaliado sobre a própria divisão.

   **Não havendo task simultânea, DELETE a seção.** Seção opcional não aplicável é deletada,
   nunca preenchida com um grupo de uma task só.
4. **Posicione os checkpoints ANTES da fase que eles destravam**, com o gate correspondente
   de `.ai/agent/human-gates.md#Resumo` e a obrigatoriedade explícita.
 Checkpoint depois da fase que
   ele deveria aprovar é registro, não gate.
5. **Declare a estratégia de verificação em COMANDO**, nos dois níveis: por task e da entrega
   inteira. "rodar os testes" não é comando. E aponte onde o **baseline** foi capturado — em
   Level 3 e acima ele mora em `verification_baseline{}`, no estado.
6. **Escreva o critério de conclusão de forma VERIFICÁVEL.** "a entrega está estável" não é
   critério; "o disparo roda por sete dias sem duplicidade, medido pelo contador por
   campanha" é. O critério é o que decide se a entrega pode fechar, e critério subjetivo
   transfere essa decisão para a impressão de quem lê.
7. **Liste os riscos da entrega com `RISK-NNN`**, a fase afetada e a mitigação. Os ids seguem
   o esquema do registry e podem ser os mesmos do design doc — o risco é o mesmo, a vista é
   outra.
8. **Grave `planning.delivery_map_done = true`** depois de o artefato existir em disco e
   passar o lint.

## Saída esperada

- `.ai/deliveries/<delivery-id>/planning.md`, no formato de
  `.ai/templates/planning.md`, com a seção de tasks paralelas **preenchida ou deletada**;
- `planning.delivery_map_done = true`;
- `risks[]` no estado, quando houver risco de entrega a registrar.

## Limites

- **Escreve UMA seção de um arquivo COMPARTILHADO.** `planning.md` é escrito por cinco
  skills, cada uma no seu bloco: leia o arquivo inteiro, insira ou substitua as seções
  deste bloco e **preserve o resto byte a byte**. Reescrevê-lo a partir do template apaga o
  trabalho de quem veio antes, e apaga em silêncio. A regra inteira, com o limite
  declarado, está no cabeçalho de `.ai/templates/planning.md`.
- **Não é cronograma, e não estima prazo.** Nenhuma data, nenhuma duração, nenhum "sprint".
  Prazo é decisão de quem conduz a entrega, e um mapa com datas passa a ser cobrado como
  compromisso de calendário — o que troca a pergunta "o que falta ser verdade?" pela pergunta
  "estamos atrasados?".
- **Não fatia tasks.** O mapa diz quais tasks pertencem a cada fase; quem as cria, com
  fronteira e arquivos permitidos, é `.ai/skills/task-slicing.md`.
- **Não decide a ordem de merge.** Isso é `.ai/skills/pr-strategy.md`. Fase e PR não são a
  mesma divisão: uma fase pode entrar em dois PRs, e um PR nunca atravessa duas fases.
- **Não aprova checkpoint.** O mapa **posiciona** o checkpoint; quem o abre e registra a
  resposta é `.ai/skills/human-checkpoint.md`.
- **A disjunção conferida é de STRING de caminho, não de arquivo.** `src/a.py` e `./src/a.py`
  não se cruzam para o verificador, e `src/` com `src/a.py` também não. Ao conferir, escreva
  os caminhos na mesma forma em que os cards os escrevem.
