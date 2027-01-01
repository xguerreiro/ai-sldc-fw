---
skill: "spec-planning"
use_when: "Modo Planner de uma entrega Level 3, depois da clarificação e antes de qualquer task. Não é usada em Level 1 nem Level 2: nesses níveis a spec é artefato que não reduz risco."
loads: [".ai/templates/planning.md — o bloco comum, de .ai/templates/planning.md#Nível e risco a .ai/templates/planning.md#Verificação — TASK-<NNN>", ".ai/agent/level-policy.md", ".ai/agent/registry.md#Esquemas de ID"]
avoid_loading: ["código fonte do repositório", "templates de implementação", ".ai/examples/", "docs/", "entregas que não são a ativa"]
---

# Skill: spec planning

## Objetivo

Operar em **modo Planner**: do objetivo para **requisitos com ID**, dos requisitos para
**critérios testáveis**, e dos critérios para a **rastreabilidade** que fecha o círculo.

O princípio que justifica o investimento: **requisito ruim que passa custa a entrega
inteira; código ruim que passa custa um PR.** Por isso o que se compra aqui é
rastreabilidade — todo requisito tem ID, todo ID tem task — e não volume de prosa.

A instância se chama **`spec.md`** e vive em `.ai/deliveries/<delivery-id>/planning.md`. O nome
é contrato: o verificador encontra o artefato por nome, e instância fora do padrão existe em
disco e é **invisível ao lint** — artefato presente com governança ausente.

## Entrada mínima

- O objetivo da mudança, em uma frase.
- A saída do discovery, com caminho real por afirmação.
- A classificação (nível e risco) e a seleção de artefatos.
- As perguntas respondidas e as premissas registradas por
  `.ai/skills/delivery-clarification.md` — `planning.clarification_done` tem de ser `true`
  antes de escrever a spec.

## Protocolo

1. **Escreva o Objetivo**: o **quê** e o **por quê**, em até 3 frases. Nunca o **como**. A
   primeira frase que descreve implementação é o sinal de que a spec virou design doc — e o
   design doc é **outro artefato, de Level 4** (`.ai/templates/planning.md`), com teto
   próprio e seção própria de alternativas descartadas. Em Level 3 ele não é gerado; em
   Level 4 ele existe, e a spec continua não sendo ele.
2. **Derive os requisitos funcionais**, um por linha, cada um com um **`REQ-NNN` único na
   entrega**. `REQ-001`–`REQ-099` é funcional; `REQ-100`+ é não funcional
   (`.ai/agent/registry.md#Esquemas de ID`). **`REQ-` nunca é reutilizado**
: requisito removido mantém o
   número e sai do escopo.
3. **Escreva cada requisito em EARS**, um dos cinco padrões, com o texto começando
   literalmente por uma destas formas:
   - **Ubíquo** — `O sistema DEVE <comportamento>`
   - **Evento** — `QUANDO <gatilho>, o sistema DEVE <comportamento>`
   - **Estado** — `ENQUANTO <estado>, o sistema DEVE <comportamento>`
   - **Condição** — `SE <condição>, ENTÃO o sistema DEVE <comportamento>`
   - **Indesejado** — `SE <falha>, ENTÃO o sistema DEVE <mitigação>`

   O padrão **Indesejado** é o que a prosa esquece. Se a entrega tem um ponto de falha
   externo — broker, integração, timeout — e nenhum requisito começa com `SE`, a spec está
   descrevendo só o caminho feliz.
4. **Abra a seção de requisitos não funcionais apenas se houver** requisito de desempenho,
   volume, prazo, segurança ou disponibilidade. Não havendo, **delete a seção** — não a
   preencha com `N/A`.
5. **Escreva um bloco de critérios de aceite por requisito**, em `### REQ-NNN`, com as três
   linhas `Dado` / `Quando` / `Então`. O teste de qualidade é único: **quem lê sabe qual
   teste escrever**. Critério sem `Então` observável não é critério — é intenção.
6. **Registre as premissas** no formato do template: a premissa e, em uma linha, o impacto
   se ela for falsa. `nenhuma` é resposta válida.
7. **Escreva o Fora de escopo, e ele não pode ficar vazio.** Toda entrega deixa algo de
   fora; fronteira não escrita é fronteira não pensada.
8. **Preencha a Rastreabilidade**, uma linha por `REQ`, com a task que o atende e a
   referência ao critério. Fechamento nos dois sentidos:
   - **sem REQ órfão** — requisito declarado e ausente da tabela;
   - **sem task fantasma** — task na tabela que não existe no estado da entrega nem tem
     card em disco.
9. **Confira o teto de 40 linhas.** Spec Level 3 que não cabe em 40 linhas é sinal de
   Level 4, e a saída correta é **voltar à classificação**, não encolher o texto para caber.
10. **Reavalie o nível e escreva `Reclassificação após a spec`**, antes do Gate 1. Com a
    spec escrita, refaça as perguntas que separam o nível atribuído do vizinho
    (`.ai/agent/level-policy.md`, "Dúvida entre dois níveis") e registre se o nível se
    mantém, sobe ou desce, com uma frase por critério que mudou. Mudando, atualize o
    `level` do estado e o `- nível:` do bloco de classificação na mesma escrita. **Descer**
    exige a premissa em `assumptions`, nomeando o nível em que a entrega ficou, os booleanos
    do nível de cima em `false` e os blocos do nível de cima apagados. **Subir para L4** abre
    o planejamento do L4. A reclassificação aparece na pergunta do Gate 1
    (`.ai/skills/human-checkpoint.md`).
11. **Grave `artifacts.spec = done`** no estado da entrega, depois de a spec existir em
    disco e passar o lint — nunca antes.

## Saída esperada

- `.ai/deliveries/<delivery-id>/planning.md`, no formato de `.ai/templates/planning.md`, com as
  seções `(OBRIGATÓRIA)` presentes e as `(OPCIONAL)` não aplicáveis **deletadas**;
- `artifacts.spec = done` no estado da entrega;
- o relato, em uma mensagem, dos `REQ` criados e de qual task atende cada um.

## Limites

- **Escreve UMA seção de um arquivo COMPARTILHADO.** `planning.md` é escrito por cinco
  skills, cada uma no seu bloco: leia o arquivo inteiro, insira ou substitua as seções
  deste bloco e **preserve o resto byte a byte**. Reescrevê-lo a partir do template apaga o
  trabalho de quem veio antes, e apaga em silêncio. A regra inteira, com o limite
  declarado, está no cabeçalho de `.ai/templates/planning.md`.
- **Não implementa código.** Nenhum arquivo fonte é aberto para escrita por esta skill.
  Modo Planner e modo Implementer não se misturam na mesma passada
  (`.ai/agent/operating-modes.md`).
- **Para Level 3 a spec é o único bloco de planejamento.** Design, mapa da entrega,
  estratégia de PR, revisão de risco e plano de rollback são Level 4 e acima, e são
  **deletados** num Level 3.
- **Não fatia a entrega em tasks.** Isso é `.ai/skills/task-slicing.md`, e fatiar aqui
  produziria divisão sem orçamento de diff e sem fronteira declarada.
- **Não decide contrato.** Se a mudança toca borda pública, quem prepara a decisão é
  `.ai/skills/contract-check.md`, e quem decide é o humano no Gate 1.
- **Não escreve `N/A`.** Seção opcional não aplicável é deletada, nunca preenchida.
