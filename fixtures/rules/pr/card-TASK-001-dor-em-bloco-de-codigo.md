# TASK-001 — exportar as campanhas visíveis em CSV

## Objetivo (OBRIGATÓRIA)

Devolver o CSV das campanhas visíveis ao solicitante.

## Arquivos permitidos (OBRIGATÓRIA)

- `src/c.py`

## Fora de escopo (OBRIGATÓRIA)

- o filtro por período, que não entra nesta entrega

## Critérios de aceite (OBRIGATÓRIA)

- devolve o CSV das campanhas visíveis — observável por: `tests/test_a.py::test_csv`

## Comando de verificação (OBRIGATÓRIA)

```bash
python3 -m pytest tests -q
```

## Orçamento de diff esperado (OBRIGATÓRIA)

- nível da mudança: `3`
- arquivos previstos: `1`

## Definition of Ready (OBRIGATÓRIA)

- [x] objetivo cabe em uma frase
- [x] checkpoints obrigatórios aprovados

O formato do checklist, para quem preencher o próximo card:

```markdown
## Definition of Ready (OBRIGATÓRIA)

- [ ] objetivo cabe em uma frase
- [ ] checkpoints obrigatórios aprovados
```

## Baseline da verificação (OBRIGATÓRIA)

- exit code na árvore limpa: `0`
- falhas já existentes: `nenhuma`
