# TASK-001 — ciclo de disparo com claim de idempotência

## Objetivo

Disparar cada campanha vencida uma vez por janela, gravando o claim antes do efeito.

## Arquivos permitidos

- `src/campanhas/scheduler.py`
- `src/campanhas/repository.py`
- `tests/test_scheduler.py`

## Fora de escopo

- reagendamento de campanha que falhou no disparo
- observabilidade da fila de disparo

## Critérios de aceite

- o disparo acontece uma vez por janela — observável por: `tests/test_scheduler.py::test_dispara_uma_vez_por_janela`
- a segunda passada na mesma janela não dispara — observável por: `tests/test_scheduler.py::test_nao_dispara_duas_vezes_na_mesma_janela`
- o claim é gravado antes do efeito — observável por: `tests/test_scheduler.py::test_claim_registrado_antes_do_disparo`

## Comando de verificação

```bash
python3 -m pytest tests -q
```

## Orçamento de diff esperado

- nível da mudança: `4`
- arquivos previstos: `3`

## Dependências

- nenhuma

## Definition of Ready

- [x] objetivo cabe em uma frase
- [x] arquivos permitidos em lista fechada
- [x] critérios de aceite observáveis por comando
- [x] checkpoints obrigatórios aprovados
