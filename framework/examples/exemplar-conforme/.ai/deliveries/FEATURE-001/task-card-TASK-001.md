# TASK-001 — expor o campo opcional `tags` no GET de campanhas

## Objetivo

Devolver o campo `tags` na resposta do GET de campanhas quando o cliente pedir o filtro.

## Arquivos permitidos

- `src/campanhas/controller.py`
- `src/campanhas/dto.py`
- `tests/test_campanhas.py`

## Fora de escopo

- filtrar campanhas pelo valor de `tags` no banco
- expor `tags` em qualquer outro endpoint
- tocar o repositório legado

## Critérios de aceite

- o GET devolve `tags` quando a query traz o parâmetro — observável por: `tests/test_campanhas.py::test_get_campanhas_aceita_tags`
- a ausência do parâmetro mantém a resposta anterior — observável por: `src/campanhas/dto.py:3`

## Comando de verificação

```bash
python3 -m pytest tests/test_campanhas.py -q
```

## Orçamento de diff esperado

- nível da mudança: `2`
- arquivos previstos: `3`
- orçamento do nível: conforme `.ai/agent/level-policy.md` (fonte única — este card não
  repete os números da tabela)

## Definition of Ready

- [x] objetivo cabe em uma frase
- [x] lista de arquivos permitidos é fechada e cada caminho existe ou será criado por esta task
- [x] fora de escopo não está vazio
- [x] todo critério de aceite tem forma observável declarada
- [x] o comando de verificação foi executado na árvore limpa e o baseline está registrado
- [x] nenhuma pergunta aberta que mude contrato, regra de negócio, risco, rollout/rollback ou divisão
- [x] a classificação é Level 1 ou 2 e não há contrato, schema, segurança, dado sensível ou operação crítica envolvidos

## Baseline da verificação

- exit code na árvore limpa: `0`
- falhas já existentes: `nenhuma`
