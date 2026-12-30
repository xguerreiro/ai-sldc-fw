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
| scheduler novo | `ausente` |
| claim / lock / idempotência | `ausente` |
| evento assíncrono | `ausente` |
| risco de duplicidade | `ausente` |
| entidade presa em estado intermediário | `ausente` |
| migração sensível | `ausente` |
| necessidade de rollback operacional | `ausente` |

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

## Premissas

- o campo `tags` já existe na persistência e não exige migração.

## Artefatos não gerados

> Em Level 2 o discovery é leve e vive na conversa: as seções de evidência deste template
> são deletadas. A lista abaixo é a lista (b) de `.ai/skills/artifact-selection.md`.

| Seção ou artefato | Motivo da omissão (uma linha) |
|---|---|
| `planning.md` | Level 2 não tem artefato de planejamento: a mudança é de uma camada e o teste que cobre o endpoint já existe |
| `safety.md` | nenhuma superfície de risco muda e a entrega não é operacional: `tags` é rótulo de campanha, sem dado de pessoa |
| `approvals.md` | o contrato é puramente aditivo, então nenhum gate de `.ai/agent/human-gates.md` é obrigatório antes do merge |
| seções de evidência do discovery | em Level 2 o discovery é leve e vive na conversa, conforme `.ai/agent/level-policy.md` |
