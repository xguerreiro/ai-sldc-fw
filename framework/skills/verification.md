---
skill: "verification"
use_when: "Antes da primeira alteração (passo 0, baseline) e depois de implementar. Também na intenção isolada de verificar: 'rode os testes', 'verifique'."
loads: ["AGENTS.md", "o task card da mudança corrente"]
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

0. **Passo 0, obrigatório — baseline.** **Antes de qualquer alteração**, rode a verificação
   na **árvore limpa** e **registre a lista de testes que já falham**, nome por nome, mais o
   exit code obtido. Este passo não é opcional e não é adiável para depois da
   implementação.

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
5. **Nesta versão, o baseline vive no resumo da mudança** (e no relatório de implementação,
   em Level 2). A partir da F6 ele passa a ser dado estruturado no estado da entrega.
6. **Reporte**: comando executado, exit code, falhas da mudança, falhas pré-existentes
   (citando o baseline), correções colaterais.

## Saída esperada

- O comando exato que rodou, as duas vezes.
- O exit code das duas execuções.
- A lista de falhas do baseline, nome por nome.
- A classificação de cada falha atual: da mudança, pré-existente ou correção colateral.
- Declaração explícita quando o baseline **não** pôde ser capturado — e, nesse caso, toda
  falha tratada como falha da mudança.

## Limites

- Não conserta teste. Falha é reportada; a correção é outra passada pela rota.
- Não classifica falha como pré-existente sem baseline capturado antes.
- Não troca o comando de verificação por outro mais fácil de passar, nem restringe o alvo
  (um arquivo de teste em vez da suíte) sem dizer que restringiu.
- Não interpreta saída no lugar do exit code.
- Não inventa nome de teste nem contagem de testes: o que entra no relatório é o que a
  execução imprimiu.
