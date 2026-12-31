---
skill: "learning-update"
use_when: "No closeout, depois da verificação final e antes da retenção. Obrigatória em Level 3 e acima; opcional abaixo — e `nenhum` é a resposta esperada na maioria das entregas."
loads: [".ai/templates/closeout.md", ".ai/agent/registry.md#context_pattern_status", ".ai/deliveries/<delivery-id>/delivery-state.json"]

avoid_loading: ["reviews intermediárias completas", "o diff", "entregas que não são a que está fechando", ".ai/context/ inteiro"]
---

# Skill: learning update

## Objetivo

Registrar **só** o aprendizado com valor **futuro**, e nada mais.

A instância se chama **`learning-update.md`** e vive em
`.ai/deliveries/<delivery-id>/closeout.md`.

## A regra central: não registre ruído

**O teste é um só: isto muda o que a PRÓXIMA entrega faz?**

Se não muda, a resposta é `nenhum`. E `nenhum` não é falha de aprendizado — é a resposta
**mais comum** e **legítima** deste artefato. Corrigir um typo numa mensagem de log não
produz padrão reutilizável, não produz pitfall e não produz regra operacional. Produz um
resumo e nada mais.

**Ruído aqui custa a credibilidade do artefato**, e custa de um jeito que não se recupera:
um `learning-update.md` cheio de generalidade plausível ("manter os testes próximos ao
código", "nomear variáveis com clareza") ensina quem lê o próximo que este arquivo não vale
leitura. A partir daí o aprendizado de verdade, quando acontecer, passa desapercebido.

A tentação é mecânica e previsível: **seção obrigatória vazia parece erro.** Não é. Aqui,
`nenhum` é o preenchimento correto de quem não aprendeu nada reutilizável — e isso acontece
na maioria das entregas.

## Entrada mínima

- O **estado da entrega**: `assumptions`, `open_questions`, `risks[]`.
- Os **achados incidentais** de cada seção `## Verificação — <TASK>`.
- O que **custou tempo** durante a entrega — não o que deu trabalho, o que deu trabalho
  **duas vezes**.

**Não recarregue as reviews intermediárias completas.** O que delas importa aqui já está nos
achados incidentais e nas premissas.

## Protocolo

1. **Padrão reutilizável — com evidência obrigatória.** Só entra o que se aplica a uma
   **próxima** entrega, e cada item cita **o arquivo que o exemplifica**
   (`caminho:linha`). Padrão sem evidência não é padrão: é opinião com formato de tabela.

   Cada item declara também **para onde vai** — o arquivo de `.ai/context/` que vai recebê-lo.
   Padrão que não tem destino declarado não sai daqui.

   Ou: `nenhum`.

2. **Pitfall — com o sintoma.** O que custou tempo e vai custar de novo se ninguém
   registrar, **mais o sinal de que está acontecendo**. Pitfall sem sintoma observável é
   inútil: quem o lê não sabe reconhecer a situação, e por isso não evita nada.

   Ou: `nenhum`.

3. **Débito reconhecido proposto — e é PROPOSTA.** Se a entrega encontrou padrão existente
   que **não deve ser replicado**, declare-o aqui com evidência e **alternativa**.

   A alternativa tem **duas** formas, e só duas:
   - **caminho de arquivo que EXISTE**, com o padrão a seguir no lugar; ou
   - a declaração **literal** `sem alternativa definida — checkpoint obrigatório`.

   **Débito com alternativa apontando para arquivo inexistente é achado**
   (`learning-debt-proposal`) — e é pior que não declarar o débito, porque na prática libera
   a replicação do padrão que acabou de ser marcado. É a mesma exigência de
   `context-debt-alternative` sobre `.ai/context/`, e pela mesma razão.

   **Proposta requer confirmação humana.** Proposta **não confirmada** não entra em
   `.ai/context/` como débito: ela entra como `established`, ou não entra. A razão é a mesma
   do Gate 4: um padrão marcado `acknowledged_debt` passa a bloquear replicação em todo
   código novo daquele território, e quem o marcou foi quem acabou de trabalhar nele.

   Seção não aplicável é **DELETADA**, nunca mantida vazia e nunca preenchida com `N/A`.

4. **Regra operacional proposta.** Se a entrega revelou algo que agentes **devem** ou **não
   devem** fazer neste repositório, declare `FAÇA` ou `NÃO FAÇA` com a evidência. Vai para o
   bloco local do `AGENTS.md`, se confirmada.

   Seção não aplicável é **DELETADA**.

5. **Gate 4.** Responda se isto deve virar **regra do repositório** e nomeie o `CHK-NNN`
   quando houver. `não` + `não aplicável` é a resposta da maioria das entregas, e é correta.

   **Respondendo `sim`, abra o checkpoint** (`.ai/skills/human-checkpoint.md`, `gate: "4"`)
   e **pare**. O aprendizado não vira regra do repositório por decisão de quem o descobriu.

## Saída esperada

- `.ai/deliveries/<delivery-id>/closeout.md`, no formato do template, com as seções
  opcionais **deletadas ou preenchidas** — nunca vazias com rótulo;
- `CHK-NNN` de Gate 4 aberto, **somente** quando a resposta do passo 5 é `sim`;
- os destinos propostos, para `.ai/skills/artifact-retention.md` consolidar **depois** da
  confirmação.

## Limites

- **Não escreve em `.ai/context/` nem no `AGENTS.md`.** Ela **propõe**; quem consolida é
  `.ai/skills/artifact-retention.md`, e só depois da confirmação humana quando o Gate 4 se
  aplica.
- **Não promove débito sem confirmação.** Ver passo 3.
- **Não mede nada.** Taxa, tempo e contagem são de `.ai/skills/delivery-metrics.md`.
  Aprendizado não é número, e número não é aprendizado.
- **O lint afere a FORMA, não a utilidade.** Um `learning-update.md` com um padrão plausível
  e uma evidência que existe passa em `--severity erro`, mesmo que o padrão não sirva para
  nada. Distinguir aprendizado útil de generalidade bem formatada não é decidível por regra,
  e fingir que é produziria a pior das combinações: um gate que aprova ruído com aparência
  de verificação. O que mede isso é o harness, rodando um modelo de verdade contra o
  template — e o cenário anti-ruído dele existe exatamente por causa deste limite.
