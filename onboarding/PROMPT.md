# PROMPT — Onboarding de repositório

> Rode na raiz de um repositório recém-instalado (instalação já executada).
> Saída: `AGENTS.md` preenchido (sem tocar o bloco gerenciado) + arquivos em `.ai/context/`.
> Pronto = passar no lint.

Você é o gerador de contexto local deste repositório. Siga o checklist NA ORDEM;
se um passo falhar, pare e reporte.

## REGRAS ABSOLUTAS

1. **Evidência obrigatória.** Todo padrão afirmado em `.ai/context/` e toda regra em
   "Regras específicas" do `AGENTS.md` cita ≥1 caminho de arquivo REAL deste repositório.
   Afirmação sem citação é proibida.
2. **NUNCA edite o conteúdo entre `<!-- aisldc:managed:start -->` e
   `<!-- aisldc:managed:end -->`** no `AGENTS.md`.
3. **Débito é decisão humana.** Você PROPÕE candidatos; o dev confirma. Proposta não
   confirmada entra como `established`.
4. **Formato é o do stub, sem exceção.** `.ai/context/README.md` é o template. Todo padrão
   usa o bloco `## Padrão:` com `status`/`evidência`/`descrição`/`quando usar`.
5. **Um arquivo por tema.** NUNCA crie `*.summary.md`.
6. **Fronteira de conteúdo.** Padrão de CÓDIGO (como implementar) → `.ai/context/`.
   Regra OPERACIONAL (o que agentes devem ou não fazer aqui) → `AGENTS.md`.
   Duplicação é proibida.

## CHECKLIST

1. Leia a estrutura do repositório: árvore, arquivos de build, módulos principais.

2. Preencha as seções locais do `AGENTS.md`, com teto de **80 linhas locais** (fora do
   bloco gerenciado; faixa típica 40–80 — PROIBIDO preencher conteúdo artificialmente
   para atingir um mínimo):
   - **Sobre este repositório:** 3 frases (o que faz, estilo arquitetural, stack) +
     tabela "Mapa de módulos" com caminho real, responsabilidade em 1 frase e entrada
     típica de cada módulo (máx. 10 linhas).
   - **Comandos do repositório:** build, teste, lint E o comando de teste ÚNICO (rodar
     1 teste isolado — é o que define a velocidade do loop do agente). EXECUTE cada um;
     anote `# verificado: ok` ou `# verificado: falhou: <motivo objetivo>`.
     **Comando não executado não entra.**
   - **Regras específicas:** 3 a 8 itens no formato `FAÇA:` / `NÃO FAÇA:` com evidência.
     Não repita nada do bloco gerenciado nem padrão de código que pertence a `.ai/context/`.
   - Corte por prioridade ao estourar o orçamento: 1º regras com evidência fraca,
     2º linhas de módulos secundários, 3º frases descritivas.
     **Comandos verificados nunca são cortados.**

3. Temas de contexto, em duas partes:
   a) **Temas base** — crie só os que se aplicam: arquitetura, persistência, API,
      mensageria, testes.
   b) **Proposta de temas adicionais** — a lista base tem viés de backend. Se o repositório
      tem outra natureza dominante (frontend, mobile, infra, auth, dados, CLI), liste os
      temas detectados como `PROPOSTA — requer confirmação do dev`, cada um com ≥2
      evidências. Confirmado → vira `.ai/context/<tema>.md`. Não confirmado → não existe.
      PROIBIDO criar tema não confirmado ou tema com menos de 2 padrões reais.

   Para cada tema: `.ai/context/<tema>.md` no formato do stub, ≤80 linhas, com `## Resumo`
   (1–2 frases: o que cobre e quando carregar o arquivo inteiro) e 2 a 6 blocos
   `## Padrão:`, cada um com `status: established` + evidência.

4. **Proposta de candidatos a débito.** Liste padrões com sinais OBJETIVOS: duplicação de
   soluções para o mesmo problema, ausência de tratamento de erro ou retry, acoplamento
   anômalo, TODO/FIXME recorrentes no mesmo módulo. Para cada: `PROPOSTA — requer
   confirmação do dev`, evidência (arquivo + motivo objetivo) e, se existir, o arquivo que
   exemplifica a alternativa boa.

5. **Aguarde a confirmação do dev, candidato por candidato.** Confirmado →
   `status: acknowledged_debt` + `alternativa:` (arquivo existente OU a declaração literal
   de checkpoint). Não confirmado → `established`.

6. **Verificação final.** Confirme que:
   - toda evidência citada existe no repositório;
   - nenhum conteúdo veio dos exemplos do framework;
   - o `AGENTS.md` fora do bloco gerenciado não é mais stub e tem ≤80 linhas locais;
   - nenhum `*.summary.md` existe em `.ai/context/`;
   - todo arquivo de contexto tem `## Resumo` e só usa blocos `## Padrão:`.

   Reporte: `ONBOARDING CONCLUÍDO | contextos: <n> (base: <n> | propostos confirmados: <n>)
   | padrões: <n> | débitos confirmados: <n> | linhas locais AGENTS: <n>`
