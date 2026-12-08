# Relatório de implementação — TASK-001

## Diff planejado × diff real

| | Planejado | Real |
|---|---|---|
| arquivos | `3` | `3` |
| lista | `src/campanhas/scheduler.py`, `src/campanhas/repository.py`, `tests/test_scheduler.py` | `src/campanhas/scheduler.py`, `src/campanhas/repository.py`, `tests/test_scheduler.py` |

- divergência: nenhuma

## Critérios de aceite com evidência

| Critério | Evidência | Situação |
|---|---|---|
| o disparo acontece uma vez por janela | `tests/test_scheduler.py::test_dispara_uma_vez_por_janela` | `cumprido` |
| a segunda passada na mesma janela não dispara | `tests/test_scheduler.py::test_nao_dispara_duas_vezes_na_mesma_janela` | `cumprido` |
| o claim é gravado antes do efeito | `tests/test_scheduler.py::test_claim_registrado_antes_do_disparo` | `cumprido` |

## Resultado da verificação

- comando executado: `python3 -m pytest tests -q`
- exit code: `0`

## Baseline

- exit code na árvore limpa: `0`
- falhas pré-existentes: `nenhuma`

## Achados incidentais

- `src/campanhas/repository_legado.py:5` replica o padrão marcado como débito reconhecido;
  registrado, não corrigido nesta task
