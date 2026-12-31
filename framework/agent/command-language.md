# Command language — atalhos naturais em PT-BR

Estes comandos são **atalhos opcionais**. Linguagem natural continua válida e é o caminho
principal: "preciso adicionar um campo opcional no retorno do endpoint de pedidos" roteia
igual a "/iniciar-mudanca". Quem precisa decorar comando para pedir uma mudança não usa o
framework — contorna.

O atalho serve para quem já conhece a etapa e quer pular a conversa de abertura. Ele
**não** muda a rota, não dispensa a classificação e não autoriza nada que a linguagem
natural não autorizaria: a política é sempre `.ai/agent/delivery-router.md`.

Só existem atalhos para as etapas que esta versão atende. Atalho para intenção que o
framework não atende seria uma porta para um corredor inexistente.

## Etapa: iniciar mudança

Reconhecidos como esta intenção:

- `iniciar mudança`
- `nova mudança`
- `quero mudar <coisa>`
- `preciso implementar <coisa>`
- `adicione <coisa>`
- `corrija <coisa>`
- `refatore <coisa>`
- `planeje <coisa>`
- `classifique esta mudança`

**Comportamento:** discovery mínimo, classificação, perguntas só sobre contrato, regra,
risco, rollout/rollback ou divisão — e então segue enxuto (Level 1 ou 2 sem contrato) ou
**para e reporta**.

## Etapa: implementar

Reconhecidos como esta intenção:

- `implemente`
- `implemente a task <id>`
- `execute`
- `continue`
- `pode fazer`

**Comportamento:** confirma escopo e arquivos permitidos, implementa dentro da fronteira,
roda a verificação, resume. Achado incidental vira registro, não correção.

## Etapa: verificar

Reconhecidos como esta intenção:

- `verifique`
- `rode os testes`
- `rode o lint`
- `está passando?`
- `qual o baseline?`

**Comportamento:** executa a verificação declarada do repositório e separa falha da mudança
de falha pré-existente, pelo baseline. Resultado pelo exit code.

## Etapa: intervenção humana — responder a um checkpoint

Esta etapa é diferente de todas as outras deste arquivo: **o atalho não é do agente, é do
humano.** Nas demais, o humano abrevia um pedido de trabalho; aqui ele registra uma
**decisão**, e o agente é quem a transcreve.

Reconhecidos como esta intenção:

- `aprovo CHK-001`
- `rejeito CHK-002`
- `use a alternativa B`
- `pode seguir com a opção A`
- `aprovado, mas <condição>`
- `não, isso não vai agora`

**Comportamento:** registra a decisão em `human_checkpoints{}` **com as palavras do
usuário**, atualiza o artefato do checkpoint, grava `planning.gate1_approved = true` quando
o gate for o 1, e só então avalia o guard de saída da sala de espera.

**O atalho não encurta a citação.** `aprovo CHK-001` registra `aprovo CHK-001` — não
"aprovado", não "o usuário aprovou", não "aprovou o CHK-001". O que o agente escreve em
`decision_quote` é o que o humano digitou, e a diferença entre as duas coisas é a diferença
entre evidência e relato.

**Condicional é parte da decisão.** `aprovado, mas faz o PR #42 primeiro` é aprovação
condicional: a condição entra na citação e vira dependência na coluna `Depende de` da
linha de fatia (ou task `blocked`) ou follow-up.

**Rejeição não é convite a reformular a pergunta.** `rejeito CHK-002` leva a `BLOCKED`.

## O que nenhum atalho faz

- Nenhum atalho pula a classificação de nível.
- Nenhum atalho autoriza implementar Level 3 ou mais.
- Nenhum atalho dispensa a lista de arquivos permitidos.
- Nenhum atalho substitui a captura do baseline antes da primeira alteração.
- Nenhum atalho carrega skill fora da intenção roteada — o carregamento é propriedade do
  roteador e de `.ai/agent/context-loading-policy.md`.
- **Nenhum atalho aprova um gate.** `implemente` não vale como resposta a checkpoint
  pendente, silêncio não vale como aprovação, e nenhuma frase do agente vale como citação
  literal de ninguém.

Atalho é abreviação de pedido, nunca abreviação de governança.
