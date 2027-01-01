---
skill: "artifact-retention"
use_when: "No closeout da entrega, antes de qualquer remoção de artefato. Obrigatória em Level 3 e acima; em Level 1 e 2 só quando houve diretório de entrega."
loads: [".ai/templates/closeout.md", ".ai/templates/audit-record.md", ".ai/agent/registry.md#delivery_final_status", ".ai/agent/registry.md#context_pattern_status", ".ai/deliveries/<delivery-id>/delivery-state.json"]

avoid_loading: ["reviews intermediárias completas", "o diff", "código fonte", "entregas que não são a que está fechando"]
---

# Skill: retenção de artefato

## Objetivo

Decidir, para **cada** artefato da entrega que está fechando, para onde ele vai — e então
executar a decisão **na ordem certa**, que é a única coisa aqui que não é reversível.

O princípio: **o repositório preserva conhecimento durável, não o rastro completo da
execução.** Estado transitório ajuda durante a entrega e vira ruído depois do merge. Mas a
decisão, o aprendizado e a dívida ficam.

## Entrada mínima

- O **estado da entrega** — `follow_ups{}`, `decisions[]`, `transitions`, `risks[]`.
- O **closeout** preenchido (`.ai/templates/closeout.md`).
- O **learning update**, quando houver (`.ai/skills/learning-update.md`).

**Não** recarregue as reviews intermediárias completas: o que delas sobrevive já está no
closeout. Recarregá-las no closeout é pagar a entrega inteira para fechá-la.

## Os três destinos

Todo artefato da entrega vai para **um** destes três, e a classificação é deste arquivo.

| Destino | O que | Onde fica |
|---|---|---|
| **Permanente** | decisão (`DEC-`), padrão de código, regra operacional, aprendizado | `docs/decisions/`, `.ai/context/`, `AGENTS.md` |
| **Arquivo morto** | o que serve para **auditoria** e não para operação: transições, métricas, follow-ups, resumo do closeout | `.ai/deliveries/_archive/<id>-audit.json` + `closeout.md` |
| **Transitório** | estado, planejamento com as fatias, relatórios, reviews intermediárias | **removido** no closeout |

A linha que separa **arquivo morto** de **transitório** é uma pergunta só: *alguém vai
querer saber isto depois, e vai querer saber por quê?* Transição e contagem de PR:
auditoria. Linha de fatia de uma task mergeada: nem auditoria nem operação — o diff está no git,
que é o lugar onde a mudança realmente mora.

A linha que separa **permanente** de **arquivo morto** é outra: *isto muda o que a próxima
entrega faz?* Se muda, é permanente e sai do diretório da entrega. Se só explica o que esta
entrega fez, é arquivo morto.

## Protocolo

1. **Classifique.** Liste **todos** os arquivos do diretório da entrega e atribua um dos
   três destinos a cada um. Arquivo sem destino atribuído é arquivo que vai ser removido
   por omissão, e é exatamente assim que conhecimento durável se perde.

2. **Consolide o permanente — ANTES de remover qualquer coisa.** Grave a decisão em
   `docs/decisions/`, o padrão em `.ai/context/`, a regra operacional no bloco local do
   `AGENTS.md`. Registre cada destino em `artifact_retention.durable_knowledge_updated` e
   na seção de conhecimento durável do closeout.

   **`nenhum` é resposta válida nos três, e é a mais comum.** A alternativa — inventar um
   padrão para não deixar a seção vazia — é pior que não aprender nada: um padrão colhido de
   uma amostra de **um**, escrito em `.ai/context/`, passa a ser replicado por few-shot em
   todas as mudanças seguintes.

3. **Grave o registro de auditoria.** `.ai/deliveries/_archive/<delivery-id>-audit.json`, no
   schema de `.ai/templates/audit-record.md`:
   - copie `transitions`, `decisions[]` e `follow_ups{}` do estado;
   - escreva `level_initial`, `level_final` e `reclassifications` a partir da seção
     `Reclassificação após a spec` do `planning.md` e do `level` do estado, **antes** de
     remover o `planning.md` (`.ai/templates/audit-record.md`, regra 4);
   - preencha `metrics` com `.ai/skills/delivery-metrics.md`;
   - aponte `closeout_summary_path` para o `closeout.md`;
   - escreva `closed_at`, e a partir dele o arquivo é **imutável**.

   Copie o `closeout.md` para `_archive/` junto. O registro é dado estruturado; o closeout é
   o documento que uma pessoa lê.

4. **Resolva os follow-ups obrigatórios — ou não feche.** Para cada follow-up com
   `required_before_closeout: true`:
   - abra a issue (ou o item de backlog) e escreva o número em `backlog_ref`;
   - mude o `status` para `tracked`.

   **`backlog_ref` que aponta para issue inexistente é pior que nenhum follow-up:** ele
   consome a sensação de ter tratado o risco e não trata nada. Quem cobra isso é
   `backlog-ref-verifiable`, pela camada 2b de `.ai/metrics/verify.sh` — e sem `gh` ela se
   declara **não executada** em vez de passar calada.

   Havendo follow-up obrigatório que **não** ganhou âncora, o estado vai para
   `BLOCKED_BY_REQUIRED_FOLLOW_UP` e `final_status` para
   `blocked_by_required_follow_up`. **Parar é o resultado correto.** Escrever `closed` com
   dívida obrigatória aberta é achado de `state-closed-followup`, e é a entrega fechando
   mentindo.

5. **Remova o transitório — e só agora.** Depois de os passos 2 e 3 terem terminado, e com
   o arquivo do registro **existindo em disco**. Então grave:
   - `artifact_retention.strategy` com a estratégia aplicada;
   - `artifact_retention.audit_record_path` com o caminho do registro;
   - `artifact_retention.transient_artifacts_removed: true`.

   **A ordem é regra e tem executor.** `retention-order` acusa
   `transient_artifacts_removed: true` com `audit_record_path` vazio ou apontando arquivo
   que não existe. Nada é removido antes de o permanente estar consolidado e o registro
   gravado — porque a remoção é irreversível e o registro é a única coisa que sobrevive a
   ela.

6. **Atualize `final_status`**, com o valor que a situação pede:

   | Situação | `final_status` |
   |---|---|
   | nenhum follow-up obrigatório aberto | `closed` |
   | todos os obrigatórios em `tracked` com âncora | `closed_with_required_follow_up_tracked` |
   | algum obrigatório sem âncora | `blocked_by_required_follow_up` |

## Saída esperada

- `.ai/deliveries/<delivery-id>/closeout.md`, no formato do template, com a seção de
  conhecimento durável **respondida** (`nenhum` vale);
- `.ai/deliveries/_archive/<delivery-id>-audit.json` com `closed_at` e o bloco `metrics`;
- o permanente gravado em `docs/decisions/`, `.ai/context/` e/ou `AGENTS.md`;
- `follow_ups{}`, `artifact_retention{}` e `final_status` no estado;
- o transitório removido — **se e somente se** o registro existir.

## Limites

- **Não decide o que é conhecimento durável sozinha quando a resposta é "isto deve virar
  regra do repositório".** Essa é a pergunta do **Gate 4** (`.ai/agent/human-gates.md`), e
  ela é humana. A skill **propõe** e abre o checkpoint; ela não promove padrão a regra.
- **Não remove nada fora do diretório da entrega.** Nem `.ai/context/`, nem
  `docs/decisions/`, nem código. Se a classificação sugerir remover algo fora, pare e
  reporte: é decisão de outra natureza.
- **Não reescreve registro de auditoria fechado.** Correção de métrica é **evento novo** no
  arquivo, nunca a troca do valor antigo pelo novo. `archive-immutable`, camada 3 de
  `.ai/metrics/verify.sh`, compara o último commit que toca o arquivo com o `closed_at`
  declarado dentro dele.
- **O lint afere a ORDEM e a EXISTÊNCIA, não a completude da classificação.** Um closeout
  que classifica cinco dos oito artefatos e remove os oito passa em `retention-order` se o
  registro existir. O que reduz isso é o passo 1 ser uma lista explícita; o limite está
  declarado aqui em vez de fingido como cobertura.
