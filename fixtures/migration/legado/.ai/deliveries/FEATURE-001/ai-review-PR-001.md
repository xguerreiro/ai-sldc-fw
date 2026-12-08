# AI Review — PR-001

## Modo de revisão

- Modo: independent
- Âncora de independência: https://github.com/org/repo/actions/runs/900118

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
disparo. É a escolha declarada no design, e não um achado do diff

## Rollback

nenhum

## Descrição × diff

nenhum

## Recomendação

ok_for_human_review
