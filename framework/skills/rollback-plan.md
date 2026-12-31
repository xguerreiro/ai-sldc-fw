---
skill: "rollback-plan"
use_when: "Level 5 sempre; em Level 4 quando houver scheduler, job, fila, evento, migração de dados, integração externa ou mudança de contrato em produção. Antes da implementação."
loads: [".ai/templates/safety.md", ".ai/deliveries/<delivery-id>/planning.md", ".ai/deliveries/<delivery-id>/safety.md"]
avoid_loading: ["o diff", "código fonte", ".ai/examples/", "entregas que não são a ativa"]
---

# Skill: plano de rollback

## Objetivo

Responder, antes do código, **como se para o efeito** e **como se desfaz a mudança** — nessa
ordem, que não é a ordem intuitiva.

**Desligar vem antes de reverter.** É mais barato, é mais rápido e não depende de deploy.
Plano que começa pelo `git revert` começa pelo caminho mais lento disponível, e é o caminho
que alguém vai ter de escolher no pior momento possível.

A instância se chama **`rollback-plan.md`** e vive em
`.ai/deliveries/<delivery-id>/safety.md`.

## Entrada mínima

- O **design doc**, com o fluxo e o caminho de falha.
- A **revisão de risco**, quando existir — a seção de reversibilidade dela é a entrada direta
  da seção `Reverter` daqui.
- A classificação, que diz se a entrega é **operacional**.

## Protocolo

1. **Liste os cenários de falha**, cada um com **como se percebe** e a gravidade. Cenário sem
   sinal observável não é cenário: é uma preocupação. O sinal é o que faz alguém olhar o
   plano.
2. **Desligar sem reverter, primeiro.** Existe forma de parar o efeito sem desfazer o deploy?
   Nomeie o **mecanismo** (feature flag, config, desabilitar job), o **comando** executável e
   o **tempo até o efeito parar** — com a base da estimativa.

   `não existe` é resposta legítima, e é uma das informações mais valiosas do artefato:
   significa que a única saída é reverter, e que a janela de exposição é o tempo de um deploy.

   **Tempo "instantâneo" sem base é número inventado.** A base é o ciclo do scheduler, o TTL
   do cache, o intervalo de poll — algo que se possa conferir.
3. **Reverter, depois.** Passos numerados e **executáveis**, na ordem. E então as duas linhas
   que o artefato existe para forçar:
   - **o que não é revertido pelo deploy anterior** — dado migrado, mensagem publicada,
     notificação enviada, cobrança feita. `nada` é resposta válida e precisa ser verdade;
   - a **compensação** para o que não volta. Sem compensação possível, diga isso: é um risco
     declarado, não um campo em branco.
4. **Dados**, se houve migração ou escrita de schema: a migração é reversível, onde está o
   script de reversão (ou `não existe`), e qual perda de dado é possível. Não havendo
   migração, **delete a seção**.
5. **Grave `planning.is_operational` e `planning.rollback_plan_done`** no estado.
   `is_operational` segue a definição única de `.ai/agent/level-policy.md`, seção "A
   escalada tem regra". `is_operational: true` é o que torna este plano **obrigatório** em Level 4 — a regra é
   `l4-rollback-when-operational` — e permanecer em Level 3 com ele em `true` é achado de
   `escalation-operational`, salvo premissa registrada.
6. **A seção "Validação do rollback" fica EM BRANCO até o rollback ser exercitado.** Isto é a
   instrução mais importante da skill, e é contraintuitiva: deixar seção obrigatória vazia
   parece erro, e aqui é o estado correto de quem ainda não testou.

   Quando o rollback **for** exercitado de verdade, preencha os **quatro** campos — como foi
   exercitado (ambiente e procedimento), quando (ISO 8601 UTC), resultado observado, e quem
   executou — e **só então** grave `rollback_validated: true` no estado.

   `rollback_validated: true` com a seção ausente, vazia ou com os `<…>` do template é achado
   de `rollback-validated-evidence`. **Rollback não testado é intenção**, e preencher os
   quatro campos com texto plausível é fabricação — do tipo mais caro, porque o que ela
   fabrica é a confiança de que existe saída.

## Saída esperada

- `.ai/deliveries/<delivery-id>/safety.md`, no formato de
  `.ai/templates/safety.md`, com a seção de dados **preenchida ou deletada** e a de
  validação **em branco até o exercício**;
- `planning.is_operational` e `planning.rollback_plan_done` no estado;
- `rollback_required: true` quando a entrega exige rollback planejado;
- `rollback_validated: true` **somente** depois do exercício, com os quatro campos em disco.

## Limites

- **Escreve UM dos dois blocos de um arquivo COMPARTILHADO.** `safety.md` traz a revisão de
  risco e o plano de rollback, e os dois são independentes: leia o arquivo inteiro, insira
  ou substitua as seções deste bloco e **preserve o resto byte a byte**. A regra inteira,
  com o limite declarado, está no cabeçalho de `.ai/templates/safety.md`.
- **Não executa o rollback e não executa o exercício dele.** Exercitar rollback toca
  ambiente, e ambiente é decisão operacional de quem responde por ele. A skill **define** o
  procedimento e **registra** o resultado quando alguém o executa.
- **Não marca `rollback_validated` por conta própria.** O campo é consequência do exercício,
  nunca da existência do plano. Nenhum plano bem escrito valida a si mesmo.
- **Não decide se a entrega é operacional.** Quem classifica é
  `.ai/skills/change-classification.md`, pela escalada por operação. Esta skill **grava** o
  campo a partir daquela decisão.
- **O lint afere a PRESENÇA dos quatro campos, não a veracidade deles.** `Quem executou:
  @alguem` passa, e um exercício que nunca aconteceu com quatro campos plausíveis passa. O
  que reduz isso é a âncora — ambiente e instante que outra pessoa pode conferir — e ela está
  pedida no template em vez de exigida por regra. O limite está declarado em
  `.ai/lint/rules.yaml`.
