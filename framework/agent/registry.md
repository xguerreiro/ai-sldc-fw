# Registry — vocabulário fechado do AI SLDC Framework

> **Nível de mudança: `fundacional`.** Alterar este arquivo é quebra de contrato na
> fundação: exige decision-log em `docs/decisions/` e bump **MAIOR**. Adição que não
> altera nem remove contrato existente é `fundacional-aditivo` e permite bump **MENOR**.
> Ver `EVOLUTION.md` no repositório do framework.

Este arquivo é a **fonte única** de enums e esquemas de ID. Nenhum outro artefato declara
enum próprio: ou usa um valor listado aqui, ou aponta o arquivo proprietário do conceito
na tabela de delegação.

Identificadores são sempre **inglês, ASCII, sem acento**. A prosa é PT-BR.

## Esquemas de ID

| Prefixo | Uso | Formato | Escopo de unicidade |
|---|---|---|---|
| `FEATURE-` | entrega | `FEATURE-NNN` | repositório |
| `REQ-` | requisito funcional | `REQ-NNN` (`001`–`099`) | entrega |
| `REQ-` | requisito não funcional | `REQ-1NN` (`100`+) | entrega |
| `TASK-` | task de implementação | `TASK-NNN` | entrega |
| `PR-` | pull request da entrega | `PR-NNN` | entrega |
| `CHK-` | checkpoint humano | `CHK-NNN` | entrega |
| `DEC-` | decisão registrada | `DEC-NNN` | repositório |
| `FU-` | follow-up | `FU-NNN` | entrega |
| `RISK-` | risco identificado | `RISK-NNN` | entrega |

`NNN` é decimal de três dígitos com zeros à esquerda (`001`, `042`, `100`). Acima de
`999` o campo cresce para a quantidade de dígitos necessária, sem mudar o prefixo.

**`DEC-` e `REQ-` nunca são reutilizados.** Decisão revogada mantém o número e muda de
status; requisito removido mantém o número e some do escopo. Reciclar número apaga
rastro: um `REQ-007` que significou duas coisas em momentos diferentes torna qualquer
auditoria de cobertura inconclusiva.

Os demais prefixos também não são reutilizados dentro do escopo de unicidade da própria
entrega.

## `schema_version`

**Versão vigente: `"1.0"`.**

**Não existe conjunto de versões aceitas.** O eixo da tolerância não é uma lista de
versões; é o **estado da entrega**:

- **entrega aberta** — exige a `schema_version` vigente. Estado aberto em versão
  diferente da vigente é achado de erro, não aviso.
- **entrega fechada ou congelada** — mantém a MINOR em que foi fechada e fica **isenta**
  das regras de contrato novo. Entrega concluída não é reaberta para satisfazer uma
  regra que não existia quando ela foi fechada.

A **fonte única** da versão vigente é uma constante no verificador
(`.ai/lint/check-artifacts.py`), confrontada com o `schema_version` do template do
estado da entrega por **check automático** no repositório central (check 1 de
`validate-source.sh`). Dois lugares declarando a versão e nenhum check confrontando-os é
como uma versão vigente se torna duas.

### Nota de piso

`1.0` é o **piso** do framework. Não existe estado em formato anterior a `1.0` e não há
script de migração para versões inexistentes. Qualquer `schema_version` menor que `1.0`
é achado de erro, nunca candidato a migração.

## Enums de propriedade deste registry

### `context_pattern_status`

Status de um padrão documentado em `.ai/context/`.

| Valor | Significado |
|---|---|
| `established` | padrão vigente; pode ser replicado em código novo |
| `acknowledged_debt` | padrão existente com débito reconhecido; **nunca** replicado em código novo |

**Regra de ausência.** Padrão sem o campo `status` equivale a `established`. A ausência
não gera achado — gera o valor padrão, que é o permissivo, porque a maioria dos padrões
documentados é vigente.

**Regra de débito.** `acknowledged_debt` exige **uma** das duas formas, e a exigência é
fail-closed — débito sem nenhuma das duas é achado de erro:

1. campo `alternativa:` apontando **caminho de arquivo existente** com o padrão a seguir
   no lugar; ou
2. a declaração **literal** `alternativa: sem alternativa definida — checkpoint obrigatório`,
   que obriga abrir checkpoint humano **antes** de implementar algo naquele território.

Débito reconhecido com `alternativa:` para arquivo inexistente é achado de erro: aponta
para lugar nenhum e, na prática, libera a replicação do padrão que foi marcado como
débito.

## Enums com proprietário delegado

Conceitos cujo vocabulário pertence a outro arquivo. Este registry **não** redeclara os
valores: aponta o dono. Linha marcada `— criado na F<N>` descreve um arquivo que **ainda
não existe** nesta versão do framework; a atribuição de fase é previsão do roteiro, não
contrato.

| Conceito | Arquivo proprietário | Situação |
|---|---|---|
| estados da entrega | `.ai/agent/state-machine.md` | — criado na F3 |
| status de task | `.ai/agent/state-machine.md` | — criado na F3 |
| status de PR | `.ai/agent/state-machine.md` | — criado na F3 |
| status de checkpoint | `.ai/agent/human-gates.md` | — criado na F3 |
| níveis (1–5) e orçamento de diff | `.ai/agent/level-policy.md` | — criado na F1 |
| classificação de retenção de artefato | `.ai/agent/artifact-retention.md` | — criado na F4 |

Duas regras de higiene para esta tabela, ambas vindas de defeito real em framework
anterior:

1. **Nunca aponte para arquivo inexistente sem a marca `— criado na F<N>`.** Referência
   silenciosa para arquivo que nunca existiu sobrevive a releases porque nada checa
   links.
2. **Nunca descreva um formato que não é o real.** Delegar um enum para "o bloco YAML do
   template" quando o template é JSON produz um ponteiro que não resolve. Dado
   estruturado neste framework é **JSON**, lido com `json.load`.

## Como consumir este arquivo

Enum lido de arquivo é extraído do **esqueleto JSON do template** com `json.loads`, nunca
com regex e nunca com parser escrito à mão. Se um valor precisa ser lido por código e não
está em JSON, o formato está errado — não o leitor.
