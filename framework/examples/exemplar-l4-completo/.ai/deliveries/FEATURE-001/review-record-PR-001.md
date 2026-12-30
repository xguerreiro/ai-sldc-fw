# Registro de revisão — PR-001

## O que muda

O disparo das campanhas agendadas passa a acontecer num ciclo de 60 segundos, com claim de
idempotência gravado antes do efeito. Entra atrás da flag `scheduler_campanhas`, desligada.

## Tasks incluídas

- TASK-001 — linha de `## Fatias` em `.ai/deliveries/FEATURE-001/planning.md`

## Requisitos atendidos

- REQ-001
- REQ-002
- REQ-003
- REQ-101

## O que este PR garante

- o disparo acontece uma vez por janela de minuto, com o claim gravado antes do efeito
- o pedido manual de disparo é recusado para quem não é operador

## O que este PR NÃO garante

- não garante que nenhuma janela seja perdida: um ciclo interrompido entre o claim e o
  efeito perde aquele disparo, e a escolha está declarada no fluxo de `planning.md`
- não reagenda campanha cujo disparo falhou no provedor

## Breaking change

- Classificação: nenhum
- Consumidores verificados: nenhum consumidor externo, pela tabela de consumers de
  `planning.md`

## Garantias operacionais

- Idempotência: chave `(campanha, janela de minuto)` com unicidade no banco, gravada antes
  do efeito
- Reprocessamento: o segundo ciclo da mesma janela encontra o claim e desiste
- Rollback: as seções de rollback de `safety.md` — desligar a flag `scheduler_campanhas`
  para o efeito, e o `git revert` do merge para o código

## Como verificar

```bash
python3 -m pytest tests -q
```

## Checklist

- [x] diff dentro dos arquivos permitidos da task
- [x] critérios de aceite cobertos por teste
- [x] orçamento de diff respeitado ou excesso justificado
- [x] contrato conferido contra o bloco de contrato de `planning.md`
- [x] achados incidentais registrados, não corrigidos aqui

## Modo de revisão

- Modo: independent
- Âncora de independência: <https://github.com/org/repo/actions/runs/900118>

## Scope creep

nenhum

## Ausência de teste

nenhum

## Contrato divergente

nenhum

## Arquitetura violada

nenhum

## Edge case

campanha vencida e inativa não é disparada, e o teste do ciclo cobre o caso

## Orçamento de diff

nenhum

## Risco operacional

o claim é gravado antes do efeito, então um ciclo interrompido no meio PERDE aquele
disparo. É a escolha declarada no fluxo de `planning.md`, e não um achado do diff

## Rollback

nenhum

## Descrição × diff

nenhum

## Recomendação

ok_for_human_review

## Escopo revisado

- Arquivos permitidos pela task: 3
- Arquivos tocados pelo diff: 3
- Fora dos permitidos: nenhum

## Aderência aos critérios de aceite

| Critério | Atendido | Evidência no diff |
|---|---|---|
| o disparo acontece uma vez por janela | sim | `src/campanhas/scheduler.py:8` |
| a segunda passada na mesma janela não dispara | sim | `src/campanhas/scheduler.py:11` |
| o claim é gravado antes do efeito | sim | `src/campanhas/scheduler.py:13` |

## Contrato

- Divergência em relação ao bloco de contrato: nenhuma

## Testes

- Existem testes para os critérios: sim
- Cobrem o caminho de falha: sim

## Aderência ao orçamento de diff

- Esperado: 3 · Real: 3 · Excesso justificado: não aplicável

## Riscos não tratados

- nenhum

## Achados

| Severidade | Achado | Arquivo |
|---|---|---|
| menor | a janela da chave é o minuto, e isso não está dito no nome da função | `src/campanhas/scheduler.py:17` |

## Decisão

approve_with_notes
