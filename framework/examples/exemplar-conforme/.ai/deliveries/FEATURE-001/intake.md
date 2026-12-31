# Intake — expor o campo opcional `tags` no GET de campanhas

## Nível e risco

- nível: `2`
- risco: `low`
- orçamento de diff aplicável: conforme `.ai/agent/level-policy.md` para o nível 2

## Critérios decisivos

- escopo: um campo opcional entra na resposta de um endpoint que já existe.
- camadas atravessadas: duas na borda de entrada — controller e DTO —, sem tocar
  repositório nem banco.
- contrato: a resposta ganha um campo **opcional**; nenhum campo sai e nenhum muda de
  tipo, então a ausência do parâmetro devolve exatamente a resposta anterior.
- schema: nenhuma mudança — o campo `tags` já existe na persistência.
- segurança / dado sensível: `tags` é rótulo de campanha, não tem dado de pessoa.
- migração: nenhuma.
- assincronia: nenhuma — a mudança acontece dentro da requisição.
- incerteza: nenhuma depois do discovery; os dois arquivos afetados foram abertos e o
  teste que cobre o endpoint já existe.

## Gatilhos de escalada avaliados

| Gatilho | Avaliação |
|---|---|
| scheduler novo que escreve ou dispara efeito externo | `ausente` |
| claim / lock / idempotência implementados pela mudança | `ausente` |
| evento novo ou consumidor novo | `ausente` |
| escrita não idempotente que retry, fila ou reprocessamento repetem | `ausente` |
| entidade presa em estado intermediário | `ausente` |
| migração sensível (dado a transformar ou lock que bloqueia escrita) | `ausente` |
| rollback com ação manual além do redeploy | `ausente` |

## O que faria o nível subir

- o campo deixar de ser opcional, ou algum campo existente mudar de tipo — aí a borda
  pública muda para quem já consome, e o Gate 1 passa a ser obrigatório;
- o filtro por `tags` precisar descer ao banco, o que traria o repositório e uma consulta
  nova para dentro do escopo;
- `tags` passar a carregar dado informado pelo usuário final, o que mudaria o eixo de
  segurança.

## Fatias

| Task | Objetivo | REQ | Arquivos permitidos | Fora de escopo | Verificação | Depende de |
|---|---|---|---|---|---|---|
| TASK-001 | devolver `tags` no GET quando o cliente pedir o filtro | — | `src/campanhas/controller.py`, `src/campanhas/dto.py`, `tests/test_campanhas.py` | filtrar pelo valor de `tags` no banco; expor `tags` em outro endpoint; tocar o repositório legado | `python3 -m pytest tests/test_campanhas.py -q` | — |

## Verificação — TASK-001

### Diff planejado × diff real

| | Planejado | Real |
|---|---|---|
| arquivos | `3` | `3` |
| lista | `src/campanhas/controller.py`, `src/campanhas/dto.py`, `tests/test_campanhas.py` | `src/campanhas/controller.py`, `src/campanhas/dto.py`, `tests/test_campanhas.py` |

- divergência: nenhuma
- orçamento do nível: conforme `.ai/agent/level-policy.md` — dentro

### Critérios de aceite com evidência

| Critério | Evidência | Situação |
|---|---|---|
| o GET devolve `tags` quando a query traz o parâmetro | `tests/test_campanhas.py::test_get_campanhas_aceita_tags` | `cumprido` |
| a ausência do parâmetro mantém a resposta anterior | `src/campanhas/dto.py:3` | `cumprido` |

### Resultado

- comando executado: `python3 -m pytest tests/test_campanhas.py -q`
- exit code: `0`
- falhas atribuídas a esta mudança: `nenhuma`

### Baseline

- exit code na árvore limpa: `0`
- falhas pré-existentes: `nenhuma`
- falhas que o baseline explica e que seguem falhando: `nenhuma`

### Achados incidentais

- a validação de `tags` acontece no controller e no service — `src/campanhas/controller.py:7` — é o padrão com débito reconhecido do contexto, e corrigi-lo muda contrato de erro da API

## Premissas

- o campo `tags` já existe na persistência e não exige migração.
