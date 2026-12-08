# PR Review — PR-001

## Escopo

- Arquivos permitidos pela task: 3
- Arquivos tocados pelo diff: 3
- Fora dos permitidos: nenhum

## Aderência aos critérios de aceite

| Critério | Atendido | Evidência no diff |
|---|---|---|
| o disparo acontece uma vez por janela | sim | `src/campanhas/scheduler.py:8` |
| a segunda passada na mesma janela não dispara | sim | `src/campanhas/scheduler.py:11` |
| o claim é gravado antes do efeito | sim | `src/campanhas/scheduler.py:13` |

## Testes

- Existem testes para os critérios: sim
- Cobrem o caminho de falha: sim

## Orçamento de diff

- Esperado: 3 · Real: 3 · Excesso justificado: não aplicável

## Riscos não tratados

- nenhum

## Achados

| Severidade | Achado | Arquivo |
|---|---|---|
| menor | a janela da chave é o minuto, e isso não está dito no nome da função | `src/campanhas/scheduler.py:17` |

## Decisão

approve_with_notes
