# Intake — fixture da camada 4

## Fatias

| Task | Objetivo | REQ | Arquivos permitidos | Fora de escopo | Verificação | Depende de |
|---|---|---|---|---|---|---|
| TASK-001 | ler as campanhas | REQ-001 | `src/a.py` | o formato de saída | `python3 -m pytest -q` | — |
| TASK-002 | serializar em CSV | REQ-002 | `src/b.py` | a leitura | `python3 -m pytest -q` | `TASK-001` |
