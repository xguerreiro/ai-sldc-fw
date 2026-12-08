# Learning Update — FEATURE-001

## Padrão reutilizável

| Padrão | Evidência | Vai para |
|---|---|---|
| todo efeito externo repetível grava o claim ANTES de acontecer, com chave de (entidade, janela) | `src/campanhas/scheduler.py:12` | `.ai/context/arquitetura.md` |

## Pitfall

- gravar o claim DEPOIS do efeito parece equivalente e não é: a falha entre os dois duplica
  em vez de perder — sinal de que está acontecendo: contador de disparo por campanha acima
  de 1 na mesma janela

## Débito reconhecido proposto

| Padrão | Evidência | Alternativa |
|---|---|---|
| o repositório legado concatena o filtro na string de SQL | `src/campanhas/repository_legado.py` | `src/campanhas/repository.py` |

## Regra operacional proposta

- FAÇA: registrar o claim de idempotência antes do efeito — evidência: `src/campanhas/scheduler.py`

## Gate 4

- Isto deve virar regra do repositório: sim
- Checkpoint: CHK-004
