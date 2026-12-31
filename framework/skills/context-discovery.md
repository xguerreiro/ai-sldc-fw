---
skill: "context-discovery"
use_when: "Antes de classificar e antes de planejar qualquer mudança. Em Level 1 e 2 roda em versão leve, sem produzir artefato durável."
loads: ["AGENTS.md", ".ai/agent/level-policy.md — completo só na carga completa do núcleo", ".ai/context/<arquivo do tema>", ".ai/templates/planning.md — o bloco de classificação, só Level 3+: as seções do primeiro ao segundo ponteiro a seguir; Consumidores externos só com borda pública", ".ai/templates/planning.md#Nível e risco", ".ai/templates/planning.md#Resíduos encontrados"]
avoid_loading: ["docs/", ".ai/examples/", ".ai/deliveries/_archive/", "arquivos *.summary.md", "entregas que não a ativa", "o repositório inteiro por varredura cega"]
---

# Skill: context discovery

## Objetivo

Mapear, **antes** de classificar e de planejar: regimento, estrutura relevante, padrões
aplicáveis, comandos de build/teste/lint, áreas afetadas, riscos e **desconhecidos** — com
cada afirmação ancorada em caminho de arquivo real.

## Entrada mínima

- A intenção roteada e o objeto da mudança.
- `AGENTS.md` (regimento, mapa de módulos, comandos do repositório).
- O tema da mudança, para escolher qual arquivo de `.ai/context/` abrir.

## Protocolo

1. **Leia o regimento.** `AGENTS.md`: hierarquia de autoridade, mapa de módulos, comandos e
   regras específicas do repositório. Regra local vence padrão inferido do código.
2. **Localize a área afetada** pelo caminho, não pela memória: liste os arquivos que a
   mudança provavelmente toca e **cite cada um**.
3. **Carregue contexto por tema**, segundo `.ai/agent/context-loading-policy.md`: leia a
   seção `## Resumo` do arquivo de `.ai/context/` e só prossiga se o resumo indicar
   relevância.
4. **Colete os padrões aplicáveis com evidência** — caminho e linha. Padrão marcado
   `status: acknowledged_debt` **nunca** é replicado em código novo: siga a `alternativa:`
   indicada; se a declaração for `alternativa: sem alternativa definida — checkpoint
   obrigatório`, isso é parada, não advertência.
5. **Descubra os comandos de verificação e execute-os** na árvore limpa. Comando que não
   rodou não é comando conhecido: é citação. Se um comando falhar, isso é informação —
   registre o motivo em vez de procurar outro comando que passe.
6. **Liste riscos e desconhecidos.** O desconhecido é entregável: "não sei se este endpoint
   tem consumidor externo — não achei chamador no repositório" vale mais que uma afirmação
   confiante sem evidência.
7. **Dimensione o esforço pelo nível esperado.** Level 1 e 2: discovery **leve**, resultado
   no corpo da conversa, **sem artefato durável**. Level 3+: o discovery alimenta o
   bloco de classificação do `planning.md`.

## Saída esperada

Em Level 1 e 2, no corpo da mensagem (sem arquivo):

- arquivos afetados, citados por caminho;
- padrões aplicáveis, com evidência `caminho:linha`;
- comandos de verificação, com o resultado real da execução;
- riscos e desconhecidos nomeados.

Em nível acima disso, o formato é o bloco de classificação que abre
`.ai/templates/planning.md`.

## Limites

- **Toda afirmação sobre o repositório cita caminho de arquivo real. Afirmação sem citação é
  proibida.** Esta é a regra absoluta da skill: sem ela o discovery passa a descrever um
  repositório plausível em vez deste.
- Não gera artefato durável para Level 1 e 2.
- Não varre o repositório inteiro: carrega por tema e sob demanda.
- Não usa `*.summary.md` como fonte — arquivo assim é resíduo proibido, e encontrá-lo é
  achado a reportar.
- Não classifica (é `.ai/skills/change-classification.md`) e não planeja.
- Não conserta nada do que encontra, por mais evidente que pareça.
