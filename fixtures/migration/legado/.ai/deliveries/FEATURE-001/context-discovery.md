# Context discovery — scheduler de disparo de campanhas

## Objetivo da mudança

Disparar campanhas agendadas sem intervenção manual, com retentativa segura.

## Arquivos realmente afetados

| Caminho | Por quê |
|---|---|
| `src/campanhas/scheduler.py` | é o módulo novo que roda o ciclo de disparo |
| `src/campanhas/repository.py` | passa a registrar e consultar o claim de idempotência |
| `tests/test_scheduler.py` | suíte do ciclo e da deduplicação |

## Padrões aplicáveis

| Padrão | Arquivo de contexto | Consequência para esta mudança |
|---|---|---|
| claim por chave de idempotência antes do efeito | `.ai/context/arquitetura.md` | o claim é gravado antes de `servico.disparar` |
| autorização decidida em um lugar só | `.ai/context/arquitetura.md` | o disparo manual chama `service.pode_disparar` |

## Comando de verificação do repositório

```bash
python3 -m pytest tests -q
```

## O que NÃO foi investigado

- o painel interno: ele não chama o scheduler, e nenhuma rota muda nesta entrega
