---
skill: "verification"
use_when: "Antes da primeira alteração (passo 0, baseline) e depois de implementar. Também na intenção isolada de verificar: 'rode os testes', 'verifique'."
loads: ["AGENTS.md", "a linha de fatia da mudança corrente", ".ai/templates/delivery-state.md — só em Level 3+, para gravar o baseline"]
avoid_loading: ["docs/", ".ai/examples/", ".ai/deliveries/_archive/", "templates não usados nesta etapa"]
---

# Skill: verification

## Objetivo

Executar a verificação declarada do repositório e **classificar cada falha** como falha
**da mudança** ou falha **pré-existente** — com direito de usar a segunda classificação
somente quando existir baseline capturado antes.

## Entrada mínima

- O comando de verificação declarado do repositório (seção "Comandos do repositório" do
  `AGENTS.md`, ou o comando da task).
- O estado da árvore: limpa (passo 0) ou já alterada.

## Protocolo

0. **Passo 0, obrigatório — baseline, e ele é DADO ESTRUTURADO.** **Antes da primeira
   task da entrega**, na **árvore limpa**, rode a verificação completa e grave em
   `verification_baseline{}`, no `delivery-state.json`:

   - `command` — o comando executado, literal e copiável;
   - `captured_at` — o instante da captura, ISO 8601 UTC;
   - `failing_tests` — a **lista nominal** dos testes que já falham, nome por nome.

   Este passo não é opcional e não é adiável para depois da implementação. Até a versão
   anterior o baseline vivia em **prosa**, no resumo e no relatório; agora ele é campo, e
   tem duas regras que o leem (`baseline-before-first-task` e
   `regression-against-baseline`).

   **A partir daqui, toda regressão é classificada por COMPARAÇÃO com essa lista, nunca
   por julgamento.** Entrada de `regressions_detected` com `type: preexisting` exige o
   teste presente em `verification_baseline.failing_tests` — e é regra executada.

   **Sem essa lista capturada antes, nenhuma falha pode ser classificada como
   pré-existente.** "Já estava falhando" sem baseline é autoavaliação: o agente declarando
   inocente a própria mudança, com a única evidência sendo a sua palavra. Relabelar
   regressão como pré-existente é o caminho mais curto para o próximo estado, e é por isso
   que o baseline é a âncora.

   Se a árvore **já** estiver alterada quando a skill for chamada, o baseline não pode mais
   ser capturado honestamente: **declare isso** e trate **toda** falha como falha da mudança
   até prova externa (execução no commit base, ou run de CI anterior). Fail-closed.

1. **Rode a verificação** depois da alteração, com o **mesmo** comando do passo 0. Comando
   diferente entre as duas execuções torna a comparação sem sentido.
2. **Compare as duas listas**, teste por teste:
   - falha presente no baseline e ainda presente → **pré-existente**;
   - falha ausente do baseline e presente agora → **falha da mudança**, sempre;
   - falha presente no baseline e ausente agora → **correção colateral**: registre, não
     comemore em silêncio;
   - teste que não existia antes → avalie como teste novo, não como baseline.
3. **Resultado pelo exit code.** Nenhuma verificação deste framework é avaliada por inspeção
   visual de saída. Exit code 0 é verde; qualquer outro valor é vermelho, inclusive quando a
   saída "parece ok".
4. **Nenhuma falha é omitida.** Erro ao avaliar um alvo não encerra a avaliação dos demais, e
   um achado nunca apaga outro. Com duas falhas, a mais fácil de explicar não substitui a
   outra.
5. **Registre a regressão como entrada, não como frase.** Falha da mudança vira entrada em
   `regressions_detected[]` com `test`, `type` e `resolution`, no vocabulário declarado em
   `.ai/templates/delivery-state.md`. `type: preexisting` **só** vale para teste presente
   no baseline capturado; `pre-existing` com hífen, ou qualquer valor fora do vocabulário,
   é **achado** — não pode ser a via que escapa da comparação.

   Regressão não resolvida leva a `BLOCKED_BY_REGRESSION`
   (`.ai/agent/state-machine.md`), e o estado existe exatamente para que a regressão seja
   um **fato do estado da entrega**, não uma frase no relatório.
6. **Reporte**: comando executado, exit code, falhas da mudança, falhas pré-existentes
   (citando o baseline), correções colaterais.

7. **Em Level 1 e 2 o estado é opcional** (`.ai/agent/level-policy.md`), e lá o baseline
   vive no resumo da mudança e na seção `Verificação` da task. O dado estruturado é exigido a
   partir do Level 3, que é onde o estado é obrigatório — exigir o campo onde o arquivo é
   opcional seria exigir o arquivo pela porta de trás.

## Saída esperada

- `verification_baseline{}` gravado no estado, em Level 3+, com `command`, `captured_at` e
  a lista nominal de `failing_tests`.
- O comando exato que rodou, as duas vezes.
- O exit code das duas execuções.
- A lista de falhas do baseline, nome por nome.
- A classificação de cada falha atual: da mudança, pré-existente ou correção colateral.
- Declaração explícita quando o baseline **não** pôde ser capturado — e, nesse caso, toda
  falha tratada como falha da mudança.

## Limites

- Não conserta teste. Falha é reportada; a correção é outra passada pela rota.
- Não classifica falha como pré-existente sem baseline capturado antes, e não escreve
  `type: preexisting` para teste que não está em `verification_baseline.failing_tests`.
- **Não retroage o baseline.** O verificador afere a **presença** do campo, não o instante
  da captura: um `captured_at` retroagido passa na regra. O que o pega é a lista — uma
  falha da mudança não aparece numa lista capturada na árvore limpa, então retroagir o
  baseline obriga a também **fabricar** `failing_tests`, que é um movimento muito mais
  explícito. O limite está declarado em `.ai/lint/rules.yaml`
  (`limite_declarado_baseline_retroativo`).
- Não troca o comando de verificação por outro mais fácil de passar, nem restringe o alvo
  (um arquivo de teste em vez da suíte) sem dizer que restringiu.
- Não interpreta saída no lugar do exit code.
- Não inventa nome de teste nem contagem de testes: o que entra no relatório é o que a
  execução imprimiu.
