---
skill: "contract-check"
use_when: "Antes da implementação, sempre que a mudança toca borda pública: rota, payload de resposta, contrato de evento, schema de banco, config consumida por outro sistema ou integração externa."
loads: [".ai/templates/planning.md#Consumidores externos", ".ai/templates/planning.md — as seções do primeiro ao segundo ponteiro a seguir", ".ai/templates/planning.md#Superfície afetada", ".ai/templates/planning.md#Decisão necessária", ".ai/agent/delivery-router.md", ".ai/agent/registry.md#Esquemas de ID"]

avoid_loading: ["templates de implementação", ".ai/examples/", "docs/", "entregas que não são a ativa"]
---

# Skill: contract check

## Objetivo

Explicitar o contrato **antes** da implementação: a superfície afetada, a forma antes e
depois, os **consumidores encontrados por busca executada**, e a classificação de
compatibilidade.

A diferença que justifica a skill é a palavra **encontrados**. Lista de consumidores escrita
de memória é a forma mais barata de declarar que nada quebra: ela não tem como estar errada,
porque não afirma nada verificável. Por isso o artefato exige o **comando de busca**, e o
comando é parte do contrato — não decoração.

A instância se chama **`contract-check.md`** e vive em
`.ai/deliveries/<delivery-id>/planning.md`.

## Entrada mínima

- O diff pretendido, ainda não escrito: quais arquivos e quais elementos mudam.
- A saída do discovery, com caminho real por afirmação.
- A spec da entrega, quando já existir — os `REQ` dizem qual comportamento a borda passa a
  ter.

## Protocolo

1. **Identifique a superfície afetada** a partir do diff pretendido e do discovery. Uma
   linha por elemento, com **tipo** (API REST, evento, schema de banco, config, integração
   externa), **identificação** (rota, nome do evento, tabela) e **caminho real do arquivo**.
   Caminho que você não conferiu em disco não entra.
2. **Busque os consumidores com comando real** e **registre o comando no artefato**, no
   bloco ` ```bash ` da seção. Busque por todas as formas pelas quais o elemento é
   referenciado — símbolo, rota literal, nome de evento, nome de coluna — porque cada forma
   tem um conjunto diferente de chamadores:

   ```bash
   rg -n "campaign.updated" --type ts
   rg -n "/campaigns/export"
   rg -n "\benabled\b" src/
   ```

   O placeholder do template (`<comando real, ex: ...>`) **não** é comando: deixá-lo no
   artefato é achado.

   **`nenhum` é resposta legítima, e só vale acompanhada do comando que não encontrou
   nada.** Essa é a assimetria central da skill: "não há consumidor" é uma afirmação forte,
   e a única coisa que a sustenta é a busca que voltou vazia — nomeada, copiável e
   re-executável por quem revisa.
3. **Preencha Antes × Depois**, um elemento por linha, com a **natureza** da mudança:
   `adicionado`, `removido`, `renomeado`, `tipo alterado` ou `semântica alterada`.

   **`semântica alterada` é a linha mais perigosa da tabela** e a que mais se esquece de
   preencher: ela não muda assinatura, não quebra build, e quebra comportamento. Mesmo
   campo, mesmo tipo, significado novo.
4. **Classifique a compatibilidade** em `aditiva`, `compatível` ou `breaking`, usando a
   tabela Antes × Depois e a lista de consumidores — não a impressão geral sobre a mudança.
   Sendo `breaking`, nomeie **o que quebra e para quem**, uma frase por consumidor afetado,
   e **preencha a seção de versionamento e convivência**: estratégia e prazo de remoção do
   antigo. Não sendo `breaking`, **delete** a seção de versionamento.
5. **Havendo contrato público**, grave `planning.has_contract_change = true` no estado da
   entrega, preencha a seção *Decisão necessária* com a pergunta para o **Gate 1** e o id
   `CHK-NNN` do checkpoint, e **exija o checkpoint humano**. Quem o abre e registra é
   `.ai/skills/human-checkpoint.md`: a entrega vai para `WAITING_HUMAN_CHECKPOINT` e sai de
   lá quando a aprovação estiver registrada com a **citação literal** de quem aprovou e a
   **âncora externa**. `planning.gate1_approved` permanece `false` até então, e a transição
   `PLANNING -> TASKING` fica bloqueada — o que é correto. Não o contorne escrevendo `true`
   no campo: esta skill não escreve esse campo, e a regra `gate1-written-by-checkpoint`
   reprova `true` sem o checkpoint que o escreveu.
6. **Grave `planning.contract_check_done = true`** depois de o artefato existir em disco e
   passar o lint.

## Saída esperada

- `.ai/deliveries/<delivery-id>/planning.md`, no formato de
  `.ai/templates/planning.md`, com o comando de busca **executado** registrado e a
  seção de versionamento preenchida **ou deletada**, conforme a classificação;
- `planning.contract_check_done = true` e, havendo contrato público,
  `planning.has_contract_change = true`;
- o relato da classificação de compatibilidade e, quando `breaking`, de quem é afetado.

## Limites

- **Escreve UMA seção de um arquivo COMPARTILHADO.** `planning.md` é escrito por cinco
  skills, cada uma no seu bloco: leia o arquivo inteiro, insira ou substitua as seções
  deste bloco e **preserve o resto byte a byte**. Reescrevê-lo a partir do template apaga o
  trabalho de quem veio antes, e apaga em silêncio. A regra inteira, com o limite
  declarado, está no cabeçalho de `.ai/templates/planning.md`.
- **Esta skill PREPARA a decisão de contrato; ela não a toma.** Classificar `breaking` não
  autoriza quebrar: autoriza pedir a decisão a quem responde pelo risco.
- **Não escreve `planning.gate1_approved`.** Quem aprova é humano, e o campo só é escrito
  pelo mecanismo de checkpoint (`.ai/skills/human-checkpoint.md`). Esta skill **prepara a
  pergunta**; ela não registra a resposta.
- **Não implementa, não renomeia, não migra.** O artefato antecede o diff.
- **Não afirma ausência de consumidor sem busca.** Memória, intuição e "isso é interno" não
  são evidência. Se a busca não pôde ser executada, o artefato diz isso — e a entrega para
  até que possa.
- **Não cobre consumidor fora do alcance da busca.** Cliente em outro repositório, contrato
  consumido por terceiro e integração sem código local **não** aparecem em `rg`. Quando for
  o caso, declare o limite no próprio artefato em vez de deixar a tabela sugerir cobertura
  que a busca não teve.
