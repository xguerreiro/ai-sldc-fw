---
skill: "breaking-change-detection"
use_when: "Durante a implementação, no momento em que o diff toca método ou classe público, muda assinatura, retorno, semântica, valor de enum, código de status ou contrato de evento."
loads: [".ai/deliveries/<delivery-id>/planning.md", ".ai/templates/planning.md#Compatibilidade", ".ai/templates/planning.md#Versionamento e convivência", ".ai/deliveries/<delivery-id>/planning.md — a seção Fatias"]
avoid_loading: [".ai/examples/", "docs/", "entregas que não são a ativa"]
---

# Skill: detecção de breaking change

## Objetivo

Reconhecer, **no momento em que o diff a produz**, que a mudança quebra alguém — e fazer com
que essa afirmação custe a **busca executada** dos consumidores.

A skill existe porque o contract-check acontece **antes** da implementação, e a implementação
descobre coisas. O elemento que parecia interno tinha chamador; a função que ia só ganhar um
parâmetro teve de mudar o retorno. Quando isso acontece, o caminho mais curto é seguir e
mencionar no relatório — e é esse caminho que esta skill fecha.

## Entrada mínima

- O **diff corrente**, ainda não comitado.
- A **linha de fatia** da task, com os arquivos permitidos.
- O **contract-check** da entrega, quando existir.

## Protocolo

1. **Reconheça o gatilho.** Qualquer um destes, no diff:
   - assinatura de método ou função **pública** alterada;
   - **tipo** ou **forma** do retorno alterados;
   - **semântica** alterada sem mudança de assinatura;
   - valor de **enum** removido, renomeado ou com significado novo;
   - **código de status**, rota ou verbo alterados;
   - **contrato de evento**: campo removido, renomeado, ou payload com significado novo.

   **A mudança de SEMÂNTICA sem mudança de assinatura é o caso mais perigoso da lista**, e é
   a que menos dispara atenção: uma função que passa a devolver `false` onde devolvia `true`
   não quebra compilação, passa pelo type checker, passa pela revisão de diff — e quebra
   comportamento em todo chamador que já tratava o `true`.
2. **Localize os consumidores com COMANDO REAL**, e registre o comando. Busque por **todas**
   as formas pelas quais o elemento é referenciado, porque cada forma tem um conjunto
   diferente de chamadores:

   ```bash
   rg -n "\bexportar_campanhas\b" --type py
   rg -n "campaign.updated"
   rg -n "/campaigns/export"
   ```

   `nenhum` é resposta legítima, **e só vale acompanhada do comando que não encontrou nada**.
3. **Classifique o impacto por consumidor**: `nenhum`, `requer ajuste` ou `quebra` — na
   tabela "Consumers encontrados" do contract-check, com `arquivo:linha`.
4. **Marque `tasks.<TASK>.contains_breaking_change = true`** no estado da entrega.

   A partir dessa marca, a regra `breaking-consumers-evidence` exige que o
   `contract-check.md` exista em disco **com a tabela de consumers preenchida E o comando de
   busca declarado**. Marcar o campo sem a evidência é declarar a afirmação mais forte do
   artefato e sustentá-la em nada.
5. **Atualize a classificação de compatibilidade** do contract-check para `breaking` e
   **preencha a seção de versionamento e convivência**: estratégia e prazo de remoção do
   antigo.
6. **Pare e escale.** Breaking change descoberto na implementação muda o **escopo**, não só o
   diff: ele exige a decisão do **Gate 1** (`.ai/agent/human-gates.md`) sobre quebrar ou
   versionar. A entrega volta ao checkpoint, e a task fica como está.

## Saída esperada

- O `contract-check.md` atualizado, com os consumidores **encontrados por busca executada**,
  o comando registrado, a classificação `breaking` e a seção de versionamento preenchida;
- `tasks.<TASK>.contains_breaking_change = true` no estado;
- o relato da descoberta e a **pergunta do Gate 1** apresentada a quem decide.

## Limites

- **Não decide quebrar.** Classificar `breaking` não autoriza o breaking: autoriza pedir a
  decisão a quem responde pelo risco. Quem decide é humano, no Gate 1.
- **Não versiona, não migra e não cria camada de compatibilidade na mesma passada.** Essas
  são mudanças de escopo, e escopo é o que o gate decide.
- **Não corrige os consumidores.** Chamador fora dos arquivos permitidos da task é achado
  incidental **registrado**, nunca corrigido aqui — corrigi-lo é a mudança livre com nome de
  task.
- **Não cobre consumidor fora do alcance da busca.** Cliente em outro repositório, contrato
  consumido por terceiro, integração sem código local: `rg` não os vê. Declare o limite no
  próprio contract-check em vez de deixar a tabela sugerir cobertura que a busca não teve.
- **A detecção depende de quem a executa.** Nenhum executor lê o diff para dizer "isto é
  breaking": o lint cobra a **consequência** da marca, nunca a presença dela. Entrega que
  quebra alguém e **não** marca o campo não é acusada por regra nenhuma — e esse limite é a
  razão pela qual esta skill descreve os seis gatilhos em vez de confiar no julgamento.
